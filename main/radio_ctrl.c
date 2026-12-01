/**
 * 射频控制器实现：WiFi/BLE 共存配网（方案 C：不停 BLE 不重启）
 *
 * RF 边界：本模块独占 WiFi SoftAP 启动/停止的职责。wifi_portal 只负责 HTTP 门户。
 * 共存前提：sdkconfig 已启用 CONFIG_ESP_COEX_SW_COEXIST_ENABLE，ESP32-C3 coex 模块按时间片仲裁。
 * 失败兜底：仅在 WiFi 资源彻底无法初始化时降级为旧独占方案（停 BLE + esp_restart）。
 */
#include "radio_ctrl.h"
#include "recovery_guard.h"
#include "wifi_portal.h"
#include "captive_portal.h"
#include "ble_bikepower.h"
#include "bikepower_config.h"
#include "esp_log.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_mac.h"
#include "esp_task_wdt.h"
#include "lwip/ip4_addr.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <stdio.h>
#include <string.h>

static const char *TAG = "RADIO";

#define DHCPS_OFFER_DNS 0x02

// 共存模式下的 netif/handle 句柄，退出配网时按序释放
static esp_netif_t *s_ap_netif = NULL;
static bool s_wifi_inited = false;     // esp_wifi_init 已调用且未 deinit
static bool s_event_loop_created = false;  // 自建默认事件循环（与 BLE 共用时不重复创建）
static bool s_netif_inited = false;    // 本模块调 esp_netif_init 成功（INVALID_STATE 表示别人已 init，不能 deinit）
// RF 启停与暂停标志均由应用主任务串行调用，其他任务只能投递事件。
static bool s_ble_suspended = false;
static const char s_portal_uri[] = "http://" CAPTIVE_PORTAL_HOST CAPTIVE_PORTAL_API_PATH;

// 前向声明：stop_wifi_ap 在 start_wifi_ap 失败时被复用做统一回滚
static void radio_ctrl_stop_wifi_ap(void);

static esp_err_t build_softap_ssid(char *ap_ssid, size_t ap_ssid_size)
{
    uint8_t mac[6] = { 0 };
    // 与 BLE 名同源：取 BT MAC 低 2 字节，保证 BP_XXXX 与 BPW_XXXX 后缀一致。
    esp_err_t ret = esp_read_mac(mac, ESP_MAC_BT);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "读取 BT MAC 失败 ret=%d", ret);
        return ret;
    }

    int written = snprintf(ap_ssid,
                           ap_ssid_size,
                           WIFI_SSID_FORMAT,
                           mac[4],
                           mac[5]);
    if (written < 0 || (size_t)written >= ap_ssid_size) {
        ESP_LOGE(TAG, "生成 SoftAP SSID 失败 len=%d cap=%u", written, (unsigned)ap_ssid_size);
        return ESP_ERR_INVALID_SIZE;
    }
    return ESP_OK;
}

static void configure_captive_portal_dhcp(void)
{
    if (s_ap_netif == NULL) return;

    esp_netif_dns_info_t dns = { 0 };
    IP4_ADDR(&dns.ip.u_addr.ip4,
             CAPTIVE_PORTAL_IP_A,
             CAPTIVE_PORTAL_IP_B,
             CAPTIVE_PORTAL_IP_C,
             CAPTIVE_PORTAL_IP_D);
    dns.ip.type = ESP_IPADDR_TYPE_V4;

    uint8_t offer_dns = DHCPS_OFFER_DNS;
    esp_err_t ret = esp_netif_dhcps_option(s_ap_netif,
                                           ESP_NETIF_OP_SET,
                                           ESP_NETIF_DOMAIN_NAME_SERVER,
                                           &offer_dns,
                                           sizeof(offer_dns));
    if (ret != ESP_OK) {
        ESP_LOGW(TAG, "DHCP DNS offer 配置失败 ret=%d", ret);
    }

    ret = esp_netif_set_dns_info(s_ap_netif, ESP_NETIF_DNS_MAIN, &dns);
    if (ret != ESP_OK) {
        ESP_LOGW(TAG, "DHCP DNS 地址配置失败 ret=%d", ret);
    }

    ret = esp_netif_dhcps_option(s_ap_netif,
                                 ESP_NETIF_OP_SET,
                                 ESP_NETIF_CAPTIVEPORTAL_URI,
                                 (void *)s_portal_uri,
                                 strlen(s_portal_uri));
    if (ret != ESP_OK) {
        ESP_LOGW(TAG, "DHCP Captive Portal URI 配置失败 ret=%d", ret);
    } else {
        ESP_LOGI(TAG, "DHCP 已下发 Captive Portal DNS/URI: %s", s_portal_uri);
    }

    // 显式启动 DHCP server，防止 WiFi 反复启停后 lwip 不自动启动
    // 已启动时返回 ESP_ERR_INVALID_STATE，幂等安全
    ret = esp_netif_dhcps_start(s_ap_netif);
    if (ret != ESP_OK && ret != ESP_ERR_INVALID_STATE) {
        ESP_LOGW(TAG, "DHCP server 显式启动失败 ret=%d", ret);
    } else {
        ESP_LOGI(TAG, "DHCP server 已启动（显式确保）");
    }
}

/**
 * 启动 WiFi SoftAP（共存版：不停 BLE）。
 * 初始化网络栈、事件循环、WiFi 驱动并按配置启动 AP 模式。
 * 失败时逐步回滚已分配的资源，并清理本模块记录的句柄标志。
 * 无参数。
 * 返回值：ESP_OK 表示 AP 已启动，否则为错误码。
 * 特殊行为：BLE 是否在运行由调用方决定；本函数只负责 AP，不触碰 NimBLE。
 *           成功后会记录 netif/init/event_loop 句柄标志，供 radio_ctrl_exit_wifi_coex 按序释放。
 */
static esp_err_t radio_ctrl_start_wifi_ap(void)
{
    esp_err_t ret;

    // esp_netif_init 在 BLE 启动前可能未调用过，重复调用返回 ESP_ERR_INVALID_STATE 是正常情况
    // 只有本模块真正 init 成功时才记录，stop 时才能 deinit，避免释放别人 init 的 netif
    ret = esp_netif_init();
    if (ret != ESP_OK && ret != ESP_ERR_INVALID_STATE) {
        ESP_LOGE(TAG, "esp_netif_init 失败 ret=%d", ret);
        return ret;
    }
    if (ret == ESP_OK) s_netif_inited = true;

    // 默认事件循环若已存在（NimBLE 通常已创建），重复创建返回 ESP_ERR_INVALID_STATE
    ret = esp_event_loop_create_default();
    if (ret != ESP_OK && ret != ESP_ERR_INVALID_STATE) {
        ESP_LOGE(TAG, "esp_event_loop_create_default 失败 ret=%d", ret);
        if (s_netif_inited) { esp_netif_deinit(); s_netif_inited = false; }
        return ret;
    }
    if (ret == ESP_OK) s_event_loop_created = true;

    s_ap_netif = esp_netif_create_default_wifi_ap();
    if (!s_ap_netif) {
        ESP_LOGE(TAG, "esp_netif_create_default_wifi_ap 返回 NULL");
        if (s_event_loop_created) {
            esp_event_loop_delete_default();
            s_event_loop_created = false;
        }
        if (s_netif_inited) { esp_netif_deinit(); s_netif_inited = false; }
        return ESP_FAIL;
    }

    configure_captive_portal_dhcp();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ret = esp_wifi_init(&cfg);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "esp_wifi_init 失败 ret=%d", ret);
        esp_netif_destroy(s_ap_netif);
        s_ap_netif = NULL;
        if (s_event_loop_created) {
            esp_event_loop_delete_default();
            s_event_loop_created = false;
        }
        if (s_netif_inited) { esp_netif_deinit(); s_netif_inited = false; }
        return ret;
    }
    s_wifi_inited = true;

    ret = esp_wifi_set_mode(WIFI_MODE_AP);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "esp_wifi_set_mode 失败 ret=%d", ret);
        goto fail;
    }

    wifi_config_t ap_cfg = { 0 };
    char ap_ssid[sizeof(ap_cfg.ap.ssid)] = { 0 };
    ret = build_softap_ssid(ap_ssid, sizeof(ap_ssid));
    if (ret != ESP_OK) {
        goto fail;
    }

    strncpy((char *)ap_cfg.ap.ssid, ap_ssid, sizeof(ap_cfg.ap.ssid));
    ap_cfg.ap.ssid_len = strlen(ap_ssid);
    strncpy((char *)ap_cfg.ap.password, WIFI_PASSWORD, sizeof(ap_cfg.ap.password));
    ap_cfg.ap.channel = WIFI_AP_CHANNEL;
    ap_cfg.ap.max_connection = WIFI_MAX_STA_CONN;
    ap_cfg.ap.authmode = WIFI_AUTH_WPA2_PSK;
    /*
     * PMF (Protected Management Frames) 配置：必须显式设置，避免 SA Query 超时导致 Captive Portal 失败。
     * 
     * 【注意事项/坑点】
     * ESP-IDF 默认行为可能启用 PMF required，导致 AP 强制要求 STA 响应 SA Query 验证。
     * 部分手机/操作系统不响应 SA Query，AP 会因超时断开连接，客户端反复重连无法完成
     * Captive Portal 连通性探测，最终无法自动弹出配网网页。
     * 
     * 【正确配置】
     * capable = true：AP 支持 PMF（可选），兼容支持 PMF 的客户端
     * required = false：不强制要求 STA 支持 PMF，确保所有客户端都能稳定连接
     * 
     * 【排查要点】
     * 若 WiFi 连接后无法自动弹出网页，检查日志中是否有：
     *   "STA not responded to 6 SA Query attempts"
     * 若出现此日志，说明 PMF required 配置导致连接不稳定。
     */
    ap_cfg.ap.pmf_cfg.capable = true;
    ap_cfg.ap.pmf_cfg.required = false;

    ret = esp_wifi_set_config(WIFI_IF_AP, &ap_cfg);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "esp_wifi_set_config 失败 ret=%d", ret);
        goto fail;
    }

    ret = esp_wifi_start();
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "esp_wifi_start 失败 ret=%d", ret);
        goto fail;
    }

    ESP_LOGI(TAG, "SoftAP 启动 ssid=%s ip=192.168.4.1（BLE 共存）堆=%lu", ap_ssid, (unsigned long)esp_get_free_heap_size());
    return ESP_OK;

fail:
    radio_ctrl_stop_wifi_ap();
    return ret;
}

/**
 * 关闭 WiFi SoftAP 并释放 netif/事件循环资源。
 * 按 WiFi → netif → event_loop → netif_deinit 顺序释放，与启动顺序严格相反。
 * 无参数。
 * 返回值：无。
 * 特殊行为：仅释放本模块自建的资源；不重启设备，不触碰 BLE；可重复调用（幂等）。
 */
static void radio_ctrl_stop_wifi_ap(void)
{
    if (s_wifi_inited) {
        esp_wifi_stop();
        esp_wifi_deinit();
        s_wifi_inited = false;
    }
    if (s_ap_netif) {
        esp_netif_destroy(s_ap_netif);
        s_ap_netif = NULL;
    }
    if (s_event_loop_created) {
        esp_event_loop_delete_default();
        s_event_loop_created = false;
    }
    if (s_netif_inited) {
        esp_netif_deinit();
        s_netif_inited = false;
    }
    ESP_LOGI(TAG, "SoftAP 已关闭 射频归还 BLE");
}

bool radio_ctrl_ble_suspended(void)
{
    return s_ble_suspended;
}

/**
 * 进入 WiFi 配网模式（共存版：不停 BLE 不重启）。
 * BLE 保持在线继续通知，直接启动 SoftAP + HTTP 配网门户。
 * 失败兜底：仅当 WiFi 资源彻底无法初始化时降级为旧独占方案（停 BLE + esp_restart）。
 * engine：供配网门户读写配置的功率引擎实例。
 * 返回值：无。
 * 特殊行为：在应用主任务同步执行，生命周期监督限制总耗时；超时复位恢复。
 *           正常路径BLE保持在线，不因正常配网启停复位。
 */
void radio_ctrl_enter_wifi(power_engine_t *engine)
{
    if (!recovery_guard_begin("WiFi启动")) {
        ESP_LOGE(TAG, "无法启动生命周期监督，复位恢复");
        esp_restart();
        return;
    }
    ESP_LOGI(TAG, "进入 WiFi 配网（共存模式）：BLE 保持在线");

    esp_err_t ret = radio_ctrl_start_wifi_ap();
    esp_task_wdt_reset();
    if (ret != ESP_OK) {
        // 共存启动失败：保留旧独占方案作为最后兜底，确保设备不会卡死在"无配网无 BLE"状态。
        ESP_LOGE(TAG, "共存 SoftAP 启动失败 ret=%d，降级为独占方案（停 BLE + 重启）", ret);
        s_ble_suspended = true;
        if (!ble_bikepower_stop()) {
            ESP_LOGE(TAG, "BLE 停用失败 射频未释放，强制重启");
            vTaskDelay(pdMS_TO_TICKS(RADIO_RESTART_DELAY_MS));
            esp_restart();
            return;
        }
        vTaskDelay(pdMS_TO_TICKS(RADIO_BLE_RELEASE_WAIT_MS));
        esp_task_wdt_reset();
        ret = radio_ctrl_start_wifi_ap();
        esp_task_wdt_reset();
        if (ret != ESP_OK) {
            ESP_LOGE(TAG, "独占 SoftAP 仍失败 ret=%d，重启恢复 BLE", ret);
            vTaskDelay(pdMS_TO_TICKS(RADIO_RESTART_DELAY_MS));
            esp_restart();
            return;
        }
    }

    // AP 就绪后启动 DNS 劫持，使手机连上 SoftAP 后自动弹出配网页（Captive Portal）
    esp_err_t dns_ret = captive_portal_start_dns();
    if (dns_ret != ESP_OK) {
        ESP_LOGW(TAG, "DNS 劫持启动失败，降级为手动输入 IP 配网");
    }

    ret = wifi_portal_start(engine);
    esp_task_wdt_reset();
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "HTTP 配网门户启动失败 ret=%d，关闭 WiFi 回到 BLE", ret);
        if (!captive_portal_stop_dns()) {
            ESP_LOGE(TAG, "DNS未退出，禁止释放网络资源，复位恢复");
            esp_restart();
            return;
        }
        radio_ctrl_stop_wifi_ap();
        // wifi_portal_start 失败时已通过 portal_done 的可靠完成通道通知应用层，
        // 状态机会再次调 radio_ctrl_exit_wifi 做幂等清理并恢复应有状态。
    }
    recovery_guard_end();
}

/**
 * 退出 WiFi 配网模式（共存版：关 WiFi 不重启）。
 * 关闭 HTTP 门户（wifi_portal_stop）+ SoftAP + netif，射频归还 BLE。
 * 无参数。
 * 返回值：无。
 * 特殊行为：仅清理 WiFi 侧资源；BLE 全程未停，无需重激活；不重启设备；可重复调用（幂等）。
 */
void radio_ctrl_exit_wifi(void)
{
    if (!recovery_guard_begin("WiFi退出")) {
        ESP_LOGE(TAG, "无法监督网络资源退出，复位恢复");
        esp_restart();
        return;
    }
    ESP_LOGI(TAG, "退出 WiFi 配网：关闭 HTTP + DNS + SoftAP，射频归还 BLE");
    wifi_portal_stop();
    if (!captive_portal_stop_dns()) {
        ESP_LOGE(TAG, "DNS未退出，禁止释放网络资源，复位恢复");
        esp_restart();
        return;
    }
    radio_ctrl_stop_wifi_ap();
    s_ble_suspended = false;
    recovery_guard_end();
}
