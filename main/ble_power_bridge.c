#include <string.h>

#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "host/ble_gap.h"
#include "host/ble_gatt.h"
#include "host/ble_hs.h"
#include "os/os_mbuf.h"

#include "bikepower_config.h"
#include "ble_scanner.h"
#include "ble_power_bridge.h"

typedef enum {
    PHASE_NONE, PHASE_SERVICE, PHASE_CHARS, PHASE_DESCRIPTORS,
    PHASE_SUBSCRIBE, PHASE_READ, PHASE_READY
} bridge_phase_t;

typedef struct {
    ble_bridge_status_t status;
    power_bridge_t input;
    uint16_t handle;
    uint16_t service_start;
    uint16_t service_end;
    uint16_t measurement;
    uint16_t descriptor_end;
    uint16_t cccd;
    uint8_t read_index;
    bridge_phase_t phase;
    bool procedure_pending;
    /* 发现步骤“过程结束但目标缺失”时在同一条连接上延迟重试，避免断开重连。 */
    uint8_t discovery_retries;
    uint32_t retry_at_ms;
    uint8_t failed_phase;
    bool desired;
    bool connecting;
    bool terminating;
    uint32_t generation;
    uint32_t started_ms;
    uint32_t connected_ms;
    bool command_pending;
    bool command_stop;
    bool command_temporary;
    bridge_device_t command;
} bridge_context_t;

static portMUX_TYPE s_lock = portMUX_INITIALIZER_UNLOCKED;
static const char *TAG = "bridge";
static bridge_context_t s_bridge = { .handle = BLE_HS_CONN_HANDLE_NONE };
static const uint16_t s_read_uuids[] = { 0x2a00, 0x2a29, 0x2a24, 0x2a25, 0x2a27, 0x2a26, 0x2a28 };

static uint32_t clock_ms(void)
{
    return (uint32_t)(esp_timer_get_time() / 1000);
}

static bool callback_current(uint16_t handle, void *arg)
{
    return (uint32_t)(uintptr_t)arg == s_bridge.generation && handle == s_bridge.handle;
}

static void failed(int error)
{
    s_bridge.failed_phase = (uint8_t)s_bridge.phase;
    s_bridge.status.error = error;
    s_bridge.status.state = BLE_BRIDGE_ERROR;
    s_bridge.phase = PHASE_NONE;
    s_bridge.procedure_pending = false;
}

/* 发现步骤结束：目标已找到则进入下一步；对端回“过程结束”却缺目标时，在同一条
 * 连接上延迟重试；用尽重试或收到其他错误才判定会话失败。调用方持锁。 */
static bool discovery_done(int status, bool found)
{
    s_bridge.procedure_pending = false;
    if (status == BLE_HS_EDONE && found) return true;
    if (status == BLE_HS_EDONE && s_bridge.discovery_retries < BLE_BRIDGE_DISCOVERY_RETRIES) {
        s_bridge.discovery_retries++;
        s_bridge.retry_at_ms = clock_ms() + BLE_BRIDGE_DISCOVERY_RETRY_MS;
        return false;
    }
    failed(status ? status : BLE_HS_ENOENT);
    return false;
}

/* 列出全部主服务后挑选 CPS。按 UUID 查找服务在刚连上时会偶发回“找不到”，
 * 即使对端属性表完整；列出全部服务不存在该问题。 */
static int service_cb(uint16_t handle, const struct ble_gatt_error *error,
                      const struct ble_gatt_svc *service, void *arg)
{
    portENTER_CRITICAL(&s_lock);
    if (callback_current(handle, arg)) {
        if (error->status == 0 && service) {
            if (ble_uuid_u16(&service->uuid.u) == POWER_SERVICE_UUID) {
                s_bridge.service_start = service->start_handle;
                s_bridge.service_end = service->end_handle;
            }
        } else if (discovery_done(error->status, s_bridge.service_start != 0)) {
            s_bridge.phase = PHASE_CHARS;
        }
    }
    portEXIT_CRITICAL(&s_lock);
    return 0;
}

static int char_cb(uint16_t handle, const struct ble_gatt_error *error,
                   const struct ble_gatt_chr *chr, void *arg)
{
    portENTER_CRITICAL(&s_lock);
    if (callback_current(handle, arg)) {
        if (error->status == 0 && chr) {
            if (s_bridge.measurement && !s_bridge.descriptor_end && chr->def_handle > s_bridge.measurement) {
                s_bridge.descriptor_end = chr->def_handle - 1;
            }
            if (ble_uuid_u16(&chr->uuid.u) == POWER_CHAR_UUID
                    && (chr->properties & BLE_GATT_CHR_PROP_NOTIFY)) {
                s_bridge.measurement = chr->val_handle;
            }
        } else if (discovery_done(error->status, s_bridge.measurement != 0)) {
            if (!s_bridge.descriptor_end) s_bridge.descriptor_end = s_bridge.service_end;
            s_bridge.phase = PHASE_DESCRIPTORS;
        }
    }
    portEXIT_CRITICAL(&s_lock);
    return 0;
}

static int descriptor_cb(uint16_t handle, const struct ble_gatt_error *error,
                         uint16_t chr_handle, const struct ble_gatt_dsc *dsc, void *arg)
{
    (void)chr_handle;
    portENTER_CRITICAL(&s_lock);
    if (callback_current(handle, arg)) {
        if (error->status == 0 && dsc) {
            if (ble_uuid_u16(&dsc->uuid.u) == 0x2902) s_bridge.cccd = dsc->handle;
        } else if (discovery_done(error->status, s_bridge.cccd != 0)) {
            s_bridge.phase = PHASE_SUBSCRIBE;
        }
    }
    portEXIT_CRITICAL(&s_lock);
    return 0;
}

static int subscribe_cb(uint16_t handle, const struct ble_gatt_error *error,
                        struct ble_gatt_attr *attr, void *arg)
{
    (void)attr;
    portENTER_CRITICAL(&s_lock);
    if (callback_current(handle, arg)) {
        s_bridge.procedure_pending = false;
        if (error->status == 0) {
            s_bridge.phase = PHASE_READ;
            s_bridge.status.state = BLE_BRIDGE_WAITING;
        } else {
            failed(error->status);
        }
    }
    portEXIT_CRITICAL(&s_lock);
    return 0;
}

static int read_cb(uint16_t handle, const struct ble_gatt_error *error,
                   struct ble_gatt_attr *attr, void *arg)
{
    uint8_t text[DEVICE_IDENTITY_TEXT_MAX];
    int length = attr && attr->om ? OS_MBUF_PKTLEN(attr->om) : 0;
    bool valid = error->status == 0 && length > 0 && length < (int)sizeof(text)
        && os_mbuf_copydata(attr->om, 0, length, text) == 0
        && device_identity_text_valid(text, length);
    portENTER_CRITICAL(&s_lock);
    if (callback_current(handle, arg)) {
        if (valid) {
            char *dst = s_bridge.read_index == 0 ? s_bridge.status.device_name
                : s_bridge.status.identity.fields[s_bridge.read_index - 1];
            memcpy(dst, text, length);
            dst[length] = '\0';
        }
        if (error->status != 0) {
            s_bridge.read_index++;
            s_bridge.procedure_pending = false;
            if (s_bridge.read_index >= sizeof(s_read_uuids) / sizeof(s_read_uuids[0])) {
                s_bridge.phase = PHASE_READY;
            }
        }
    }
    portEXIT_CRITICAL(&s_lock);
    return 0;
}

static int gap_cb(struct ble_gap_event *event, void *arg)
{
    uint32_t now = clock_ms();
    cps_input_t sample;
    bool parsed = false;
    if (event->type == BLE_GAP_EVENT_NOTIFY_RX) {
        uint8_t bytes[BLE_BRIDGE_CPS_INPUT_MAX];
        int length = OS_MBUF_PKTLEN(event->notify_rx.om);
        parsed = length <= (int)sizeof(bytes) && length > 0
            && os_mbuf_copydata(event->notify_rx.om, 0, length, bytes) == 0
            && cps_input_decode(bytes, length, &sample);
    }
    portENTER_CRITICAL(&s_lock);
    if ((uint32_t)(uintptr_t)arg != s_bridge.generation) {
        portEXIT_CRITICAL(&s_lock);
        return 0;
    }
    switch (event->type) {
    case BLE_GAP_EVENT_CONNECT:
        s_bridge.connecting = false;
        if (event->connect.status == 0) {
            s_bridge.handle = event->connect.conn_handle;
            s_bridge.connected_ms = now;
            s_bridge.status.connected = true;
            s_bridge.status.state = BLE_BRIDGE_DISCOVERING;
            s_bridge.phase = PHASE_SERVICE;
            s_bridge.procedure_pending = false;
        } else {
            s_bridge.desired = false;
            failed(event->connect.status);
        }
        break;
    case BLE_GAP_EVENT_DISCONNECT:
        if (event->disconnect.conn.conn_handle != s_bridge.handle) break;
        s_bridge.handle = BLE_HS_CONN_HANDLE_NONE;
        s_bridge.terminating = false;
        s_bridge.status.connected = false;
        power_bridge_disconnect(&s_bridge.input);
        if (s_bridge.desired) {
            s_bridge.desired = false;
            int error = s_bridge.status.state == BLE_BRIDGE_ERROR
                && s_bridge.status.error ? s_bridge.status.error
                                        : event->disconnect.reason;
            failed(error);
        } else {
            s_bridge.status.error = 0;
            s_bridge.status.state = BLE_BRIDGE_IDLE;
            s_bridge.phase = PHASE_NONE;
            s_bridge.procedure_pending = false;
        }
        break;
    case BLE_GAP_EVENT_NOTIFY_RX:
        if (callback_current(event->notify_rx.conn_handle, arg)
                && event->notify_rx.attr_handle == s_bridge.measurement
                && s_bridge.phase >= PHASE_READ && parsed) {
            power_bridge_receive(&s_bridge.input, &sample, now);
            if (s_bridge.input.valid_samples >= BRIDGE_VALID_SAMPLE_COUNT) {
                s_bridge.status.tested = true;
            }
        }
        break;
    default:
        break;
    }
    portEXIT_CRITICAL(&s_lock);
    return 0;
}

static bool peer_valid(const bridge_device_t *peer)
{
    if (!peer) return false;
    bridge_config_t checked;
    power_bridge_config_defaults(&checked);
    checked.source = BRIDGE_SOURCE_REAL;
    checked.device_count = 1;
    checked.devices[0] = *peer;
    return !power_bridge_config_validate(&checked);
}

esp_err_t ble_power_bridge_request(const bridge_device_t *peer, bool temporary)
{
    if (!peer_valid(peer)) return ESP_ERR_INVALID_ARG;
    portENTER_CRITICAL(&s_lock);
    bool busy = s_bridge.command_pending;
    if (!busy) {
        s_bridge.command = *peer;
        s_bridge.command_temporary = temporary;
        s_bridge.command_stop = false;
        s_bridge.command_pending = true;
    }
    portEXIT_CRITICAL(&s_lock);
    return busy ? ESP_ERR_INVALID_STATE : ESP_OK;
}

esp_err_t ble_power_bridge_request_stop(void)
{
    portENTER_CRITICAL(&s_lock);
    s_bridge.command_stop = true;
    s_bridge.command_pending = true;
    portEXIT_CRITICAL(&s_lock);
    return ESP_OK;
}

static void terminate(uint16_t handle, bool connecting)
{
    if (connecting) ble_gap_conn_cancel();
    if (handle != BLE_HS_CONN_HANDLE_NONE) {
        int rc = ble_gap_terminate(handle, BLE_ERR_REM_USER_CONN_TERM);
        if (rc == BLE_HS_ENOTCONN) {
            portENTER_CRITICAL(&s_lock);
            if (s_bridge.handle == handle) {
                s_bridge.handle = BLE_HS_CONN_HANDLE_NONE;
                s_bridge.status.connected = false;
                s_bridge.terminating = false;
            }
            portEXIT_CRITICAL(&s_lock);
        }
    }
}

void ble_power_bridge_tick(const bridge_config_t *calibration, uint32_t now)
{
    uint16_t handle;
    bool connecting;
    bool stop = false;
    bool connect = false;
    bridge_phase_t phase = PHASE_NONE;
    bridge_context_t action;

    portENTER_CRITICAL(&s_lock);
    handle = s_bridge.handle;
    connecting = s_bridge.connecting;
    if (s_bridge.command_pending) {
        bool promote = !s_bridge.command_stop && !s_bridge.command_temporary
            && handle != BLE_HS_CONN_HANDLE_NONE && !s_bridge.terminating
            && bridge_device_equal(&s_bridge.command,
                                   &s_bridge.status.peer);
        if (promote) {
            s_bridge.command_pending = false;
            s_bridge.status.temporary = false;
            s_bridge.status.peer = s_bridge.command;
            s_bridge.desired = true;
        } else if (handle != BLE_HS_CONN_HANDLE_NONE || connecting) {
            stop = !s_bridge.terminating;
            s_bridge.terminating = true;
            s_bridge.desired = false;
            s_bridge.status.state = BLE_BRIDGE_STOPPING;
            power_bridge_disconnect(&s_bridge.input);
        } else {
            s_bridge.command_pending = false;
            s_bridge.desired = !s_bridge.command_stop;
            s_bridge.terminating = false;
            if (s_bridge.desired) {
                s_bridge.status = (ble_bridge_status_t) {
                    .peer = s_bridge.command,
                    .temporary = s_bridge.command_temporary,
                    .state = BLE_BRIDGE_CONNECTING,
                };
                power_bridge_init(&s_bridge.input);
                s_bridge.started_ms = now;
            } else {
                s_bridge.status.error = 0;
                s_bridge.status.state = BLE_BRIDGE_IDLE;
            }
        }
    }
    if (s_bridge.desired && s_bridge.status.temporary
            && now - s_bridge.started_ms >= BLE_BRIDGE_TEST_MS) {
        s_bridge.desired = false;
        stop = !s_bridge.terminating;
        s_bridge.terminating = true;
        s_bridge.status.error = 0;
        s_bridge.status.state = BLE_BRIDGE_IDLE;
        power_bridge_disconnect(&s_bridge.input);
    }
    if (s_bridge.desired && handle != BLE_HS_CONN_HANDLE_NONE) {
        uint32_t last = s_bridge.input.valid_samples ? s_bridge.input.last_sample_ms : s_bridge.connected_ms;
        if (s_bridge.status.state == BLE_BRIDGE_ERROR || now - last >= BLE_BRIDGE_NO_SAMPLE_MS) {
            if (s_bridge.status.state != BLE_BRIDGE_ERROR) {
                failed(BLE_HS_ETIMEOUT);
            }
            stop = !s_bridge.terminating;
            s_bridge.terminating = true;
            power_bridge_disconnect(&s_bridge.input);
        } else if (s_bridge.phase >= PHASE_READ) {
            bridge_snapshot_t snapshot = power_bridge_snapshot(&s_bridge.input, calibration, now);
            s_bridge.status.state = snapshot.valid ? BLE_BRIDGE_VALID
                : s_bridge.status.tested ? BLE_BRIDGE_STALE : BLE_BRIDGE_WAITING;
        }
        if (!s_bridge.terminating && !s_bridge.procedure_pending
                && (int32_t)(now - s_bridge.retry_at_ms) >= 0
                && s_bridge.phase > PHASE_NONE && s_bridge.phase < PHASE_READY) {
            phase = s_bridge.phase;
            s_bridge.procedure_pending = true;
            if (phase == PHASE_SUBSCRIBE) s_bridge.status.state = BLE_BRIDGE_SUBSCRIBING;
        }
    }
    if (s_bridge.desired && handle == BLE_HS_CONN_HANDLE_NONE && !connecting) {
        connect = true;
        s_bridge.connecting = true;
        s_bridge.terminating = false;
        s_bridge.generation++;
        s_bridge.service_start = s_bridge.service_end = s_bridge.measurement = 0;
        s_bridge.descriptor_end = s_bridge.cccd = s_bridge.read_index = 0;
        s_bridge.discovery_retries = 0;
        s_bridge.retry_at_ms = 0;
        s_bridge.phase = PHASE_NONE;
        s_bridge.status.state = BLE_BRIDGE_CONNECTING;
    }
    action = s_bridge;
    portEXIT_CRITICAL(&s_lock);

    /* 诊断日志只在主任务输出：失败为 WARN，连接结果与订阅为 INFO。 */
    static ble_bridge_state_t logged_state = BLE_BRIDGE_IDLE;
    uint32_t elapsed_ms = action.started_ms ? now - action.started_ms : 0;
    (void)elapsed_ms;
    if (action.status.state != logged_state) {
        if (action.status.state == BLE_BRIDGE_ERROR) {
            ESP_LOGW(TAG, "会话失败 阶段=%u err=%d 重试=%u 距发起 %u ms",
                     action.failed_phase, action.status.error,
                     action.discovery_retries, elapsed_ms);
        } else if (logged_state == BLE_BRIDGE_CONNECTING
                   || action.status.state == BLE_BRIDGE_SUBSCRIBING) {
            ESP_LOGI(TAG, "会话 %d->%d 距发起 %u ms",
                     logged_state, action.status.state, elapsed_ms);
        }
        logged_state = action.status.state;
    }

    if (stop) terminate(handle, connecting);
    int rc = 0;
    void *arg = (void *)(uintptr_t)action.generation;
    if (connect) {
        ble_scanner_stop();
        uint8_t own_type;
        ble_addr_t peer = { .type = (uint8_t)action.status.peer.addr_type };
        memcpy(peer.val, action.status.peer.addr, sizeof(peer.val));
        rc = ble_hs_id_infer_auto(0, &own_type);
        if (!rc) {
            ESP_LOGI(TAG, "定向连接 %02x:%02x:%02x:%02x:%02x:%02x type=%u own=%u",
                     peer.val[5], peer.val[4], peer.val[3], peer.val[2],
                     peer.val[1], peer.val[0], peer.type, own_type);
            /* 定向直连已绑定地址：持续扫描窗口更快发现重启后的功率计广播，
               连接间隔等参数保持 NimBLE 默认值。 */
            struct ble_gap_conn_params params = {
                .scan_itvl = (uint16_t)(BLE_BRIDGE_CONN_SCAN_ITVL_MS * 1000 / 625),
                .scan_window = (uint16_t)(BLE_BRIDGE_CONN_SCAN_WINDOW_MS * 1000 / 625),
                .itvl_min = BLE_GAP_INITIAL_CONN_ITVL_MIN,
                .itvl_max = BLE_GAP_INITIAL_CONN_ITVL_MAX,
                .latency = BLE_GAP_INITIAL_CONN_LATENCY,
                .supervision_timeout = BLE_GAP_INITIAL_SUPERVISION_TIMEOUT,
                .min_ce_len = BLE_GAP_INITIAL_CONN_MIN_CE_LEN,
                .max_ce_len = BLE_GAP_INITIAL_CONN_MAX_CE_LEN,
            };
            rc = ble_gap_connect(own_type, &peer, BLE_BRIDGE_CONNECT_MS, &params, gap_cb, arg);
        }
        if (rc) {
            ESP_LOGW(TAG, "连接启动失败 rc=%d", rc);
            portENTER_CRITICAL(&s_lock);
            s_bridge.connecting = false;
            s_bridge.desired = false;
            failed(rc);
            portEXIT_CRITICAL(&s_lock);
        }
    } else if (phase != PHASE_NONE) {
        ble_uuid16_t uuid;
        switch (phase) {
        case PHASE_SERVICE:
            rc = ble_gattc_disc_all_svcs(handle, service_cb, arg);
            break;
        case PHASE_CHARS:
            rc = ble_gattc_disc_all_chrs(handle, action.service_start, action.service_end, char_cb, arg);
            break;
        case PHASE_DESCRIPTORS:
            rc = ble_gattc_disc_all_dscs(handle, action.measurement, action.descriptor_end, descriptor_cb, arg);
            break;
        case PHASE_SUBSCRIBE: {
            static const uint8_t enable[2] = { 1, 0 };
            rc = ble_gattc_write_flat(handle, action.cccd, enable, sizeof(enable), subscribe_cb, arg);
            break;
        }
        case PHASE_READ:
            uuid.value = s_read_uuids[action.read_index];
            rc = ble_gattc_read_by_uuid(handle, 1, 0xffff, &uuid.u, read_cb, arg);
            break;
        default:
            break;
        }
        if (rc) {
            struct ble_gatt_error error = { .status = rc };
            if (phase == PHASE_READ) read_cb(handle, &error, NULL, arg);
            else {
                portENTER_CRITICAL(&s_lock);
                failed(rc);
                portEXIT_CRITICAL(&s_lock);
            }
        }
    }
}

ble_bridge_status_t ble_power_bridge_status(const bridge_config_t *calibration, uint32_t now)
{
    portENTER_CRITICAL(&s_lock);
    ble_bridge_status_t status = s_bridge.status;
    status.sample = power_bridge_snapshot(&s_bridge.input, calibration, now);
    portEXIT_CRITICAL(&s_lock);
    return status;
}

void ble_power_bridge_radio_stop(void)
{
    portENTER_CRITICAL(&s_lock);
    uint16_t handle = s_bridge.handle;
    bool connecting = s_bridge.connecting;
    s_bridge.desired = false;
    s_bridge.command_pending = false;
    s_bridge.status.state = BLE_BRIDGE_IDLE;
    power_bridge_disconnect(&s_bridge.input);
    portEXIT_CRITICAL(&s_lock);
    terminate(handle, connecting);
}

void ble_power_bridge_host_reset(void)
{
    portENTER_CRITICAL(&s_lock);
    s_bridge.generation++;
    s_bridge.handle = BLE_HS_CONN_HANDLE_NONE;
    s_bridge.connecting = false;
    s_bridge.terminating = false;
    s_bridge.procedure_pending = false;
    s_bridge.status.connected = false;
    s_bridge.phase = PHASE_NONE;
    s_bridge.status.state = BLE_BRIDGE_ERROR;
    s_bridge.status.error = BLE_HS_ETIMEOUT;
    s_bridge.desired = false;
    power_bridge_disconnect(&s_bridge.input);
    portEXIT_CRITICAL(&s_lock);
}
