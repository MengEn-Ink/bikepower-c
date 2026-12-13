#include <assert.h>
#include <stdio.h>

#include "bridge_stubs.h"
#include "../main/ble_power_bridge.c"

static uint32_t s_now;
static int s_connects;
static int s_terminates;
static int s_reads;
static int s_measurement_reads;
static int s_subscriptions;
static uint8_t s_measurement_properties;
static bool s_has_cccd;
static bool s_info_missing;
static bool s_info_error;
static bool s_read_error;
static gap_fn s_gap;
static void *s_arg;
static bridge_config_t s_calibration;
static bridge_device_t s_peer;

int64_t esp_timer_get_time(void) { return (int64_t)s_now * 1000; }

int ble_gap_conn_cancel(void)
{
    struct ble_gap_event event = {
        .type = BLE_GAP_EVENT_CONNECT,
        .connect.status = BLE_HS_ETIMEOUT,
    };
    s_gap(&event, s_arg);
    return 0;
}

int ble_gap_terminate(uint16_t handle, int reason)
{
    s_terminates++;
    struct ble_gap_event event = {
        .type = BLE_GAP_EVENT_DISCONNECT,
        .disconnect = {
            .reason = reason,
            .conn.conn_handle = handle,
        },
    };
    s_gap(&event, s_arg);
    return 0;
}

int ble_hs_id_infer_auto(int privacy, uint8_t *type)
{
    (void)privacy;
    *type = 0;
    return 0;
}

esp_err_t ble_scanner_stop(void) { return ESP_OK; }

int ble_gap_connect(uint8_t type, const ble_addr_t *peer, int timeout,
                    void *params, gap_fn callback, void *arg)
{
    (void)type;
    assert(peer->type == s_bridge.status.peer.addr_type);
    assert(memcmp(peer->val, s_bridge.status.peer.addr, sizeof(peer->val)) == 0);
    assert(timeout == (s_calibration.device_count == 1 && !s_bridge.status.temporary
        ? (int)BRIDGE_FAST_WINDOW_MS : (int)BLE_BRIDGE_CONNECT_MS));
    const struct ble_gap_conn_params *connection = params;
    assert(connection->scan_itvl == connection->scan_window);
    s_connects++;
    s_gap = callback;
    s_arg = arg;
    return 0;
}

/* 前 s_discovery_miss 次列出全部主服务时不含 CPS，模拟对端刚连上时按类型值查找缺失。 */
static int s_discovery_miss;
static int s_discovery_calls;

int ble_gattc_disc_all_svcs(uint16_t handle, service_fn cb, void *arg)
{
    struct ble_gatt_svc gap = {1, 5, {{16}}};
    struct ble_gatt_svc cps = {10, 20, {{16}}};
    struct ble_gatt_svc dis = {30, 50, {{16}}};
    struct ble_gatt_error ok = {0};
    struct ble_gatt_error done = {BLE_HS_EDONE};
    ((ble_uuid16_t *)&gap.uuid)->value = 0x1800;
    ((ble_uuid16_t *)&cps.uuid)->value = 0x1818;
    ((ble_uuid16_t *)&dis.uuid)->value = 0x180a;
    s_discovery_calls++;
    cb(handle, &ok, &gap, arg);
    if (s_discovery_calls <= s_discovery_miss) {
        cb(handle, &done, NULL, arg);
        return 0;
    }
    cb(handle, &ok, &cps, arg);
    cb(handle, &ok, &dis, arg);
    cb(handle, &done, NULL, arg);
    return 0;
}

int ble_gattc_disc_all_chrs(uint16_t handle, uint16_t first, uint16_t last,
                            char_fn cb, void *arg)
{
    if ((first == 1 && last == 5) || (first == 30 && last == 50)) {
        static const uint16_t handles[] = {3, 32, 34, 36, 38, 40, 42};
        struct ble_gatt_error ok = {0}, done = {BLE_HS_EDONE};
        if (s_info_error) {
            struct ble_gatt_error error = {BLE_HS_ENOENT};
            cb(handle, &error, NULL, arg);
            return 0;
        }
        for (size_t i = first == 1 ? 0 : 1; !s_info_missing && i < (first == 1 ? 1 : sizeof(handles) / sizeof(handles[0])); ++i) {
            struct ble_gatt_chr info = {.def_handle = handles[i] - 1,
                .val_handle = handles[i], .uuid.u16 = BLE_UUID16_INIT(s_read_uuids[i])};
            cb(handle, &ok, &info, arg);
        }
        cb(handle, &done, NULL, arg);
        return 0;
    }
    assert(first == 10 && last == 20);
    struct ble_gatt_chr chr = {
        .def_handle = 11,
        .val_handle = 12,
        .properties = s_measurement_properties,
        .uuid.u16 = BLE_UUID16_INIT(0x2a63),
    };
    struct ble_gatt_error ok = {0};
    struct ble_gatt_error done = {BLE_HS_EDONE};
    cb(handle, &ok, &chr, arg);
    cb(handle, &done, NULL, arg);
    return 0;
}

int ble_gattc_disc_all_dscs(uint16_t handle, uint16_t first, uint16_t last,
                            desc_fn cb, void *arg)
{
    assert(first == 12 && last == 20);
    struct ble_gatt_dsc dsc = {
        .handle = 13,
        .uuid.u16 = BLE_UUID16_INIT(0x2902),
    };
    struct ble_gatt_error ok = {0};
    struct ble_gatt_error done = {BLE_HS_EDONE};
    if (s_has_cccd) cb(handle, &ok, first, &dsc, arg);
    cb(handle, &done, first, NULL, arg);
    return 0;
}

int ble_gattc_write_flat(uint16_t handle, uint16_t attr, const void *data,
                         int length, attr_fn cb, void *arg)
{
    const uint8_t *bytes = data;
    assert(attr == 13 && length == 2 && bytes[1] == 0);
    assert(bytes[0] == ((s_measurement_properties & BLE_GATT_CHR_PROP_NOTIFY) ? 1 : 2));
    s_subscriptions++;
    struct ble_gatt_error ok = {0};
    cb(handle, &ok, NULL, arg);
    return 0;
}

int ble_gattc_read_by_uuid(uint16_t handle, uint16_t first, uint16_t last,
                           const ble_uuid_t *uuid, attr_fn cb, void *arg)
{
    (void)handle; (void)first; (void)last; (void)uuid; (void)cb; (void)arg;
    return 0;
}

int ble_gattc_read(uint16_t handle, uint16_t attr_handle, attr_fn cb, void *arg)
{
    if (attr_handle == 12) {
        assert(s_measurement_properties & BLE_GATT_CHR_PROP_READ);
        s_measurement_reads++;
        struct os_mbuf om = {.data = {0, 0, 210, 0}, .length = 4};
        struct ble_gatt_attr attr = {&om};
        struct ble_gatt_error ok = {0};
        cb(handle, &ok, &attr, arg);
        return 0;
    }
    static const uint16_t handles[] = {3, 32, 34, 36, 38, 40, 42};
    assert(attr_handle == handles[s_reads % 7]);
    s_reads++;
    struct os_mbuf om = {.data = "Meter", .length = 5};
    struct ble_gatt_attr attr = {&om};
    struct ble_gatt_error ok = {s_read_error ? BLE_HS_ENOENT : 0};
    uint8_t index = s_bridge.read_index;
    cb(handle, &ok, &attr, arg);
    assert(s_bridge.read_index == index + 1);
    return 0;
}

static void reset_session(uint8_t tail)
{
    s_now = 0;
    s_connects = 0;
    s_terminates = 0;
    s_reads = s_measurement_reads = s_subscriptions = 0;
    s_measurement_properties = BLE_GATT_CHR_PROP_NOTIFY;
    s_has_cccd = true;
    s_info_missing = false;
    s_info_error = false;
    s_read_error = false;
    s_discovery_miss = 0;
    s_discovery_calls = 0;
    s_gap = NULL;
    s_arg = NULL;
    s_bridge = (bridge_context_t){.handle = BLE_HS_CONN_HANDLE_NONE};
    power_bridge_config_defaults(&s_calibration);
    s_peer = (bridge_device_t){
        .bound = 1,
        .addr_type = 0,
        .addr = {0, 0, 0, 0, 0, tail},
    };
    snprintf(s_peer.name, sizeof(s_peer.name), "Meter-%u", tail);
}

static void tick(uint32_t now)
{
    s_now = now;
    ble_power_bridge_tick(&s_calibration, now);
}

static void connected(void)
{
    struct ble_gap_event event = {
        .type = BLE_GAP_EVENT_CONNECT,
        .connect = {.status = 0, .conn_handle = 7},
    };
    s_gap(&event, s_arg);
    for (int i = 0; i < 13; i++) tick(s_now + 1);
    assert(s_bridge.phase == PHASE_READY && s_reads % 7 == 0);
}

static void notification(uint32_t now, uint16_t power)
{
    s_now = now;
    struct os_mbuf om = {
        .data = {0, 0, (uint8_t)power, (uint8_t)(power >> 8)},
        .length = 4,
    };
    struct ble_gap_event event = {
        .type = BLE_GAP_EVENT_NOTIFY_RX,
        .notify_rx = {
            .conn_handle = 7,
            .attr_handle = 12,
            .om = &om,
        },
    };
    s_gap(&event, s_arg);
}

static void failed_connect(void)
{
    struct ble_gap_event event = {
        .type = BLE_GAP_EVENT_CONNECT,
        .connect.status = BLE_HS_ETIMEOUT,
    };
    s_gap(&event, s_arg);
}

static void connect_failure_is_terminal(void)
{
    reset_session(0x11);
    assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
    tick(100);
    assert(s_connects == 1);
    failed_connect();
    assert(ble_power_bridge_status(&s_calibration, 100).state
           == BLE_BRIDGE_ERROR);
    int connects_before = s_connects;
    tick(9000);
    tick(60000);
    assert(s_connects == connects_before);
    assert(ble_power_bridge_status(&s_calibration, 60000).state
           == BLE_BRIDGE_ERROR);
}

static void samples_expire_without_internal_retry(void)
{
    reset_session(0x22);
    assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
    tick(10);
    connected();
    notification(100, 250);
    tick(100);
    assert(!ble_power_bridge_status(&s_calibration, 100).sample.valid);
    notification(1100, 250);
    tick(1100);
    ble_bridge_status_t status =
        ble_power_bridge_status(&s_calibration, 1100);
    assert(status.sample.valid && status.tested
           && status.sample.power_w == 250);
    assert(!strcmp(status.identity.fields[DEVICE_IDENTITY_SERIAL], "Meter"));

    tick(4100);
    assert(!ble_power_bridge_status(&s_calibration, 4100).sample.valid);
    assert(s_bridge.status.state == BLE_BRIDGE_STALE);
    tick(11100);
    assert(s_terminates == 1 && !s_bridge.status.connected);
    assert(s_bridge.status.state == BLE_BRIDGE_ERROR);
    int connects_before = s_connects;
    tick(60000);
    assert(s_connects == connects_before);
}

static void established(void)
{
    struct ble_gap_event event = {
        .type = BLE_GAP_EVENT_CONNECT,
        .connect = {.status = 0, .conn_handle = 7},
    };
    s_gap(&event, s_arg);
}

static void discovery_retries_in_place(void)
{
    reset_session(0x33);
    s_discovery_miss = BLE_BRIDGE_DISCOVERY_RETRIES;
    assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
    tick(10);
    established();
    int connects_before = s_connects;
    int terminates_before = s_terminates;
    for (int i = 0; i < 900; i++) {
        tick(s_now + 1);
        assert(s_bridge.status.state != BLE_BRIDGE_ERROR);
        assert(s_connects == connects_before && s_terminates == terminates_before);
    }
    assert(s_discovery_calls == BLE_BRIDGE_DISCOVERY_RETRIES + 1);
    assert(s_bridge.phase == PHASE_READY && s_reads % 7 == 0);
    notification(s_now, 250);
    notification(s_now + 1000, 250);
    tick(s_now + 1000);
    assert(ble_power_bridge_status(&s_calibration, s_now).sample.valid);
}

static void discovery_retry_exhaustion_fails(void)
{
    reset_session(0x44);
    s_discovery_miss = 99;
    assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
    tick(10);
    established();
    for (int i = 0; i < 900; i++) tick(s_now + 1);
    assert(s_discovery_calls == BLE_BRIDGE_DISCOVERY_RETRIES + 1);
    assert(s_bridge.status.state == BLE_BRIDGE_ERROR);
    assert(s_bridge.status.error == BLE_HS_EDONE && s_terminates == 1);
    int calls_before = s_discovery_calls;
    tick(s_now + 1000);
    assert(s_discovery_calls == calls_before);
}

static void temporary_session_stops_after_thirty_seconds(void)
{
    reset_session(0x33);
    assert(ble_power_bridge_request(&s_peer, true) == ESP_OK);
    tick(100000);
    connected();
    notification(100100, 180);
    notification(101100, 180);
    notification(109000, 180);
    notification(118000, 180);
    notification(127000, 180);
    tick(129999);
    assert(s_bridge.status.connected);
    tick(130000);
    assert(!s_bridge.desired && !s_bridge.status.connected);
    assert(s_bridge.status.state == BLE_BRIDGE_ERROR && !s_bridge.status.tested);
    assert(s_bridge.status.failure == BLE_BRIDGE_FAILURE_TEST_TIMEOUT);
    int connects_before = s_connects;
    tick(200000);
    assert(s_connects == connects_before);
}

static void generation_and_promotion_are_isolated(void)
{
    reset_session(0x44);
    assert(ble_power_bridge_request(&s_peer, true) == ESP_OK);
    tick(100);
    void *old_arg = s_arg;

    bridge_device_t replacement = s_peer;
    replacement.addr[5] = 0x55;
    strcpy(replacement.name, "Replacement");
    assert(ble_power_bridge_request(&replacement, false) == ESP_OK);
    tick(200);
    tick(201);
    assert(s_bridge.connecting);
    assert(bridge_device_equal(&s_bridge.status.peer, &replacement));

    struct ble_gap_event stale = {
        .type = BLE_GAP_EVENT_CONNECT,
        .connect = {.status = 0, .conn_handle = 99},
    };
    gap_cb(&stale, old_arg);
    assert(s_bridge.handle == BLE_HS_CONN_HANDLE_NONE);
    connected();
    notification(300, 200);
    notification(1300, 200);
    tick(1300);

    int connects_before = s_connects;
    assert(ble_power_bridge_request(&replacement, false) == ESP_OK);
    tick(1400);
    assert(s_connects == connects_before && s_bridge.status.connected);
    assert(!s_bridge.status.temporary && s_bridge.status.tested);
    assert(ble_power_bridge_status(&s_calibration, 1400).sample.valid);

    tick(1500);
    assert(s_bridge.desired && s_bridge.status.connected);
    ble_power_bridge_host_reset();
    tick(60000);
    assert(!s_bridge.connecting && !s_bridge.status.connected);
    assert(s_connects == connects_before);
}

static void single_saved_peer_keeps_connect_window_open(void)
{
    reset_session(0x4a);
    s_calibration.source = BRIDGE_SOURCE_REAL;
    s_calibration.device_count = 1;
    s_calibration.devices[0] = s_peer;
    assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
    tick(100);
    tick(100 + BLE_BRIDGE_CONNECT_MS);
    assert(s_connects == 1 && s_bridge.connecting);
    tick(100 + BRIDGE_FAST_WINDOW_MS - 1);
    assert(s_connects == 1 && s_bridge.connecting);
    connected();
    notification(s_now + 1, 0);
    notification(s_now + 1000, 0);
    tick(s_now);
    assert(ble_power_bridge_status(&s_calibration, s_now).sample.valid);
}

static void failed_same_peer_request_reconnects(void)
{
    reset_session(0x45);
    assert(ble_power_bridge_request(&s_peer, true) == ESP_OK);
    tick(100);
    connected();
    failed(BLE_HS_ETIMEOUT);
    assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
    tick(200);
    assert(s_terminates == 1 && !s_bridge.status.connected);
    tick(201);
    assert(s_connects == 2 && s_bridge.connecting);
}

static void clock_sample_ahead_of_tick_does_not_expire(void)
{
    reset_session(0x46);
    assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
    tick(100);
    s_now = 101;
    established();
    tick(100);
    assert(s_terminates == 0 && s_bridge.status.connected);
    connected();
    notification(1000, 250);
    notification(2001, 250);
    tick(2000);
    assert(s_terminates == 0 && s_bridge.status.connected);
    assert(ble_power_bridge_status(&s_calibration, 2000).sample.valid);
}

static void optional_identity_errors_do_not_break_power(void)
{
    for (int variant = 0; variant < 3; ++variant) {
        reset_session(0x47);
        s_info_missing = variant == 0;
        s_info_error = variant == 1;
        s_read_error = variant == 2;
        assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
        tick(100);
        established();
        for (int i = 0; i < 20; ++i) tick(s_now + 1);
        assert(s_bridge.phase == PHASE_READY && !s_bridge.procedure_pending);
        assert(s_terminates == 0 && s_bridge.status.connected);
        assert(s_reads == (variant == 2 ? 7 : 0));
        notification(1000, 250);
        notification(2000, 250);
        tick(2000);
        assert(ble_power_bridge_status(&s_calibration, 2000).sample.valid);
    }
}

static void disconnect_before_connect_callback_is_terminal(void)
{
    reset_session(0x48);
    assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
    tick(100);
    struct ble_gap_event event = {.type = BLE_GAP_EVENT_DISCONNECT,
        .disconnect = {.reason = 534, .conn = {.conn_handle = 2,
            .role = BLE_GAP_ROLE_MASTER,
            .peer_id_addr = {.type = 0}}}};
    memcpy(event.disconnect.conn.peer_id_addr.val, s_peer.addr, sizeof(s_peer.addr));
    event.disconnect.conn.peer_id_addr.val[5]++;
    gap_cb(&event, s_arg);
    assert(s_bridge.connecting);
    event.disconnect.conn.peer_id_addr.val[5]--;
    gap_cb(&event, s_arg);
    assert(!s_bridge.connecting && !s_bridge.desired);
    assert(s_bridge.status.state == BLE_BRIDGE_ERROR);
    assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
    tick(101);
    assert(s_connects == 2 && s_bridge.connecting);
}

static void temporary_setup_and_slow_notifications_are_independent(void)
{
    reset_session(0x61);
    assert(ble_power_bridge_request(&s_peer, true) == ESP_OK);
    tick(100);
    established();
    for (int i = 0; i < 13; i++) tick(4100 + i);
    assert(s_bridge.phase == PHASE_READY && s_bridge.status.connected);
    tick(5100);
    assert(s_bridge.status.connected && !s_bridge.status.tested);
    notification(6100, 0);
    tick(6100);
    assert(!s_bridge.status.tested);
    notification(10100, 0);
    tick(10100);
    assert(s_bridge.status.tested && s_bridge.status.connected);
    assert(!ble_power_bridge_status(&s_calibration, 10100).sample.valid);
    tick(15100);
    assert(!s_bridge.status.connected && s_bridge.status.state == BLE_BRIDGE_ERROR);
}

static void indication_only_uses_indication_cccd(void)
{
    reset_session(0x62);
    s_measurement_properties = BLE_GATT_CHR_PROP_INDICATE;
    assert(ble_power_bridge_request(&s_peer, true) == ESP_OK);
    tick(100);
    connected();
    assert(s_subscriptions == 1);
    notification(1000, 215);
    notification(2000, 220);
    ble_bridge_status_t status = ble_power_bridge_status(&s_calibration, 2000);
    assert(status.tested && status.sample.valid && status.sample.power_w == 220);
    assert(!status.sample.cadence_valid && s_measurement_reads == 0);
}

static void readable_meter_supplies_continuous_samples(void)
{
    // 分别验证纯 READ、无 CCCD 的混合设备、订阅成功但不推送的可读设备。
    for (int variant = 0; variant < 3; ++variant) {
        reset_session(0x63);
        s_measurement_properties = BLE_GATT_CHR_PROP_READ;
        if (variant > 0) s_measurement_properties |= BLE_GATT_CHR_PROP_NOTIFY;
        s_has_cccd = variant == 2;
        assert(ble_power_bridge_request(&s_peer, false) == ESP_OK);
        tick(100);
        established();
        for (uint32_t now = 150; now <= 14000; now += 50) tick(now);
        ble_bridge_status_t status = ble_power_bridge_status(&s_calibration, 14000);
        assert(s_subscriptions == (variant == 2 ? 1 : 0));
        assert(s_measurement_reads >= 3 && s_terminates == 0);
        assert(status.connected && status.tested && status.sample.valid);
        assert(status.sample.power_w == 210 && !status.sample.cadence_valid);
    }
}

int main(void)
{
    indication_only_uses_indication_cccd();
    readable_meter_supplies_continuous_samples();
    temporary_setup_and_slow_notifications_are_independent();
    disconnect_before_connect_callback_is_terminal();
    optional_identity_errors_do_not_break_power();
    clock_sample_ahead_of_tick_does_not_expire();
    failed_same_peer_request_reconnects();
    single_saved_peer_keeps_connect_window_open();
    connect_failure_is_terminal();
    samples_expire_without_internal_retry();
    temporary_session_stops_after_thirty_seconds();
    generation_and_promotion_are_isolated();
    discovery_retries_in_place();
    discovery_retry_exhaustion_fails();
    puts("桥接会话：通知/指示订阅、连续主动读取、不带踏频、过期、临时测试与代次隔离通过");
    return 0;
}
