#include "freertos/FreeRTOS.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "bikepower_config.h"
#include "recovery_guard.h"

static const char *TAG = "RECOVERY";
static esp_timer_handle_t s_timer;
static unsigned s_depth;
static const char *s_operation;
static int64_t s_deadline;
static portMUX_TYPE s_lock = portMUX_INITIALIZER_UNLOCKED;

static void recover_timeout(void *arg)
{
    (void)arg;
    int64_t now = esp_timer_get_time();
    portENTER_CRITICAL(&s_lock);
    bool expired = s_depth && now >= s_deadline;
    const char *operation = s_operation;
    portEXIT_CRITICAL(&s_lock);
    if (!expired) return;
    ESP_LOGE(TAG, "生命周期操作超时：%s，复位恢复而不强删协议栈任务", operation);
    esp_restart();
}

bool recovery_guard_begin(const char *operation)
{
    portENTER_CRITICAL(&s_lock);
    if (s_depth) {
        ++s_depth;
        portEXIT_CRITICAL(&s_lock);
        return true;
    }
    portEXIT_CRITICAL(&s_lock);
    if (!s_timer) {
        const esp_timer_create_args_t args = {.callback = recover_timeout, .name = "life_guard"};
        if (esp_timer_create(&args, &s_timer) != ESP_OK) return false;
    }
    portENTER_CRITICAL(&s_lock);
    s_operation = operation;
    s_deadline = esp_timer_get_time() + (int64_t)LIFECYCLE_TIMEOUT_MS * 1000;
    s_depth = 1;
    portEXIT_CRITICAL(&s_lock);
    if (esp_timer_start_once(s_timer, (uint64_t)LIFECYCLE_TIMEOUT_MS * 1000) != ESP_OK) {
        portENTER_CRITICAL(&s_lock);
        s_depth = 0;
        portEXIT_CRITICAL(&s_lock);
        return false;
    }
    return true;
}

void recovery_guard_end(void)
{
    portENTER_CRITICAL(&s_lock);
    bool stop = s_depth && --s_depth == 0;
    portEXIT_CRITICAL(&s_lock);
    if (stop) esp_timer_stop(s_timer);
}
