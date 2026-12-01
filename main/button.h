/**
 * 中断驱动按钮
 * 通用板：GPIO9（BOOT 按钮），M5Stamp C3：GPIO3（用户按钮 SW）。
 * 均为内部上拉，按下为低电平。
 * 运行环境：ESP-IDF v5.5.4
 */
#pragma once

#include <stdbool.h>
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "esp_err.h"
#include "app_events.h"

typedef struct {
    app_evt_t event;
    uint32_t timestamp_ms;
    uint32_t press_id;
} button_input_t;

bool button_poll(button_input_t *input);
bool button_take_overflow(void);
bool button_is_healthy(uint32_t now_ms);

/**
 * 初始化按钮模块。
 * 配置 GPIO 中断、创建唤醒信号量并启动 button_task，按钮使用独立静态队列。
 * app_queue：保留旧初始化接口，按钮不再占用业务队列。
 * 返回值：ESP_OK 表示初始化成功，否则为错误码。
 * 特殊行为：ISR 只做唤醒，去抖和按压时长计算都在任务上下文完成；ISR 服务已安装时跳过安装。
 */
esp_err_t button_init(QueueHandle_t app_queue);
