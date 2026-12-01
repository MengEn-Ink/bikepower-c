/**
 * 中断驱动按钮
 * 通用板：GPIO9（BOOT 按钮），M5Stamp C3：GPIO3（用户按钮 SW）。
 * 均为内部上拉，按下为低电平。
 *
 * ISR 仅释放信号量唤醒 button_task（中断上下文禁止调用 BLE/日志/队列阻塞 API）。
 * button_task 负责去抖、按住计时、长按自动重复，并向独立静态队列投递语义事件：
 *   BTN_DOWN            按下确认
 *   BTN_REPEAT(dur_ms)  按住超过短按阈值后，每 BTN_AUTO_REPEAT_MS 一次
 *   BTN_UP(dur_ms)      释放，附带本次按住总时长
 */
#include <stdatomic.h>
#include "button.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "driver/gpio.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "bikepower_config.h"
#include "app_events.h"
#include "board_detect.h"

static const char *TAG = "BTN";

static QueueHandle_t s_button_queue;
static StaticQueue_t s_queue_buffer;
static uint8_t s_queue_storage[BUTTON_EVENT_QUEUE_LEN * sizeof(button_input_t)];
static atomic_bool s_overflow;
static atomic_uint_least32_t s_heartbeat;
static uint32_t s_press_id;
static SemaphoreHandle_t s_wake;
static int s_btn_pin;

/**
 * 按钮 GPIO 中断服务函数。
 * 仅通过信号量唤醒 button_task，不在中断上下文做去抖、日志或队列发送。
 * arg：未使用的中断参数。
 * 返回值：无。
 * 特殊行为：必须保持 IRAM 安全和极短执行路径。
 */
static void IRAM_ATTR btn_isr(void *arg)
{
    (void)arg;
    BaseType_t hp = pdFALSE;
    xSemaphoreGiveFromISR(s_wake, &hp);
    if (hp) portYIELD_FROM_ISR();
}

/**
 * 读取按钮是否处于按下状态。
 * 根据 GPIO 电平判断 GPIO9 当前是否被按下。
 * 无参数。
 * 返回值：非 0 表示已按下，0 表示未按下。
 * 特殊行为：按钮使用内部上拉，低电平表示按下。
 */
static int btn_pressed(void)
{
    return gpio_get_level(s_btn_pin) == 0;
}

/**
 * 获取当前单调时间的毫秒值。
 * 作为按钮去抖和按压时长统计的统一时间基准。
 * 无参数。
 * 返回值：当前毫秒时间戳。
 * 特殊行为：基于 esp_timer，不依赖 RTC 或真实时间。
 */
static uint32_t now_ms(void)
{
    return (uint32_t)(esp_timer_get_time() / 1000);
}

/**
 * 向独立按钮队列投递事件，携带发生时间与按压代次。
 * REPEAT预留DOWN/UP槽位；关键边沿溢出后由主任务取消不完整按压。
 * type：事件类型。
 * data：附加数据，通常为按住时长。
 * 返回值：无。
 * 特殊行为：发送失败时不会重试，保持按钮任务无阻塞。
 */
static void post(app_evt_type_t type, int32_t data)
{
    button_input_t input = {
        .event = {.type = type, .data = data},
        .timestamp_ms = now_ms(),
        .press_id = s_press_id,
    };
    if (type == APP_EVT_BTN_REPEAT
        && uxQueueSpacesAvailable(s_button_queue) <= BUTTON_EDGE_RESERVE) return;
    if (xQueueSend(s_button_queue, &input, 0) != pdTRUE) {
        atomic_store(&s_overflow, true);
        ESP_LOGW(TAG, "按钮队列满，等待主任务重新同步按压");
    }
}

bool button_poll(button_input_t *input)
{
    return input && s_button_queue && xQueueReceive(s_button_queue, input, 0) == pdTRUE;
}

bool button_take_overflow(void)
{
    bool overflow = atomic_exchange(&s_overflow, false);
    if (overflow && s_button_queue) xQueueReset(s_button_queue);
    return overflow;
}

bool button_is_healthy(uint32_t now)
{
    int32_t elapsed = (int32_t)(now - atomic_load(&s_heartbeat));
    return elapsed < BUTTON_HEALTH_TIMEOUT_MS;
}

/**
 * 按钮后台任务。
 * 负责等待中断唤醒、完成去抖、统计按住时长并产生 DOWN/REPEAT/UP 事件。
 * arg：未使用的任务参数。
 * 返回值：无，本任务不返回。
 * 特殊行为：空闲最多等待一秒，周期健康更新并复核GPIO。
 */
static void button_task(void *arg)
{
    (void)arg;
    while (1) {
        atomic_store(&s_heartbeat, now_ms());
        if (!btn_pressed()
            && xSemaphoreTake(s_wake, pdMS_TO_TICKS(BUTTON_IDLE_POLL_MS)) != pdTRUE) continue;

        vTaskDelay(pdMS_TO_TICKS(BTN_DEBOUNCE_MS));
        if (!btn_pressed()) continue;       // 抖动/误触，回到空闲

        uint32_t press_start = now_ms();
        if (++s_press_id == 0) ++s_press_id;
        post(APP_EVT_BTN_DOWN, 0);
        uint32_t last_repeat = press_start;

        // 按住：轮询直到释放
        while (btn_pressed()) {
            atomic_store(&s_heartbeat, now_ms());
            uint32_t held = now_ms() - press_start;
            if (held >= SHORT_PRESS_MS &&
                (now_ms() - last_repeat) >= BTN_AUTO_REPEAT_MS) {
                // 超过短按阈值后开始周期投递 REPEAT，供状态机执行长按自动调功。
                last_repeat = now_ms();
                post(APP_EVT_BTN_REPEAT, (int32_t)held);
            }
            vTaskDelay(pdMS_TO_TICKS(BTN_POLL_MS));
            // 释放沿去抖：读到松开后再延时复读，机械抖动期间的瞬时高电平不会被误判为释放，
            // 否则长按过程中的抖动会被切成一次短按 UP，错触发调功或打断二次确认流程。
            if (!btn_pressed()) {
                vTaskDelay(pdMS_TO_TICKS(BTN_DEBOUNCE_MS));
                if (!btn_pressed()) break;
            }
        }

        uint32_t held = now_ms() - press_start;
        post(APP_EVT_BTN_UP, (int32_t)held);
    }
}

/**
 * 初始化按钮模块。
 * 配置 GPIO 输入中断、安装 ISR 服务并创建按钮后台任务。
 * app_queue：按钮事件要投递到的应用队列。
 * 返回值：ESP_OK 表示初始化成功，否则为错误码。
 * 特殊行为：模块使用二值信号量作为 ISR 到任务的唤醒桥梁；ISR 服务已安装时跳过安装。
 */
esp_err_t button_init(QueueHandle_t app_queue)
{
    (void)app_queue;
    s_button_queue = xQueueCreateStatic(BUTTON_EVENT_QUEUE_LEN, sizeof(button_input_t),
                                       s_queue_storage, &s_queue_buffer);
    if (!s_button_queue) return ESP_ERR_NO_MEM;
    atomic_store(&s_heartbeat, now_ms());
    atomic_store(&s_overflow, false);
    s_btn_pin = board_btn_pin();

    s_wake = xSemaphoreCreateBinary();
    if (!s_wake) {
        ESP_LOGE(TAG, "xSemaphoreCreateBinary 失败");
        return ESP_ERR_NO_MEM;
    }

    gpio_config_t io = {
        .pin_bit_mask = 1ULL << s_btn_pin,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_ANYEDGE,
    };
    esp_err_t ret = gpio_config(&io);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "gpio_config 失败 ret=%d", ret);
        vSemaphoreDelete(s_wake);
        s_wake = NULL;
        return ret;
    }

    ret = gpio_install_isr_service(0);
    if (ret != ESP_OK && ret != ESP_ERR_INVALID_STATE) {
        ESP_LOGE(TAG, "gpio_install_isr_service 失败 ret=%d", ret);
        vSemaphoreDelete(s_wake);
        s_wake = NULL;
        return ret;
    }
    ret = gpio_isr_handler_add(s_btn_pin, btn_isr, NULL);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "gpio_isr_handler_add 失败 ret=%d", ret);
        vSemaphoreDelete(s_wake);
        s_wake = NULL;
        return ret;
    }

    BaseType_t fr = xTaskCreate(button_task, "button_task", TASK_STACK_BTN, NULL, TASK_PRIO_BTN, NULL);
    if (fr != pdPASS) {
        ESP_LOGE(TAG, "xTaskCreate button_task 失败");
        gpio_isr_handler_remove(s_btn_pin);
        vSemaphoreDelete(s_wake);
        s_wake = NULL;
        return ESP_ERR_NO_MEM;
    }
    ESP_LOGI(TAG, "按钮任务启动 GPIO%d（中断驱动）", s_btn_pin);
    return ESP_OK;
}
