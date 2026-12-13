#include <assert.h>
#include "bridge_stubs.h"
#include "../main/ble_scanner.c"

static gap_fn s_callback;
static void *s_arg;
int ble_hs_id_infer_auto(int privacy, uint8_t *type) { (void)privacy; *type = 0; return 0; }
int ble_hs_adv_parse_fields(struct ble_hs_adv_fields *fields, const uint8_t *data, uint8_t length)
{
    static ble_uuid16_t uuid = BLE_UUID16_INIT(0x1818);
    uuid.value = data[0] ? 0x1818 : 0x180d;
    fields->num_uuids16 = 1;
    fields->uuids16 = &uuid;
    fields->name = (uint8_t *)data + 1;
    fields->name_len = length - 1;
    return 0;
}
int ble_gap_disc(uint8_t type, int32_t duration, const struct ble_gap_disc_params *params, gap_fn callback, void *arg)
{
    (void)type; (void)params;
    assert(duration > 0 && duration <= 30000);
    s_callback = callback; s_arg = arg; return 0;
}
int ble_gap_disc_cancel(void)
{
    struct ble_gap_event event = { .type = BLE_GAP_EVENT_DISC_COMPLETE };
    s_callback(&event, s_arg); return 0;
}
static void advertise_ex(uint8_t address, uint8_t type, int8_t rssi, bool cps, const char *name)
{
    uint8_t bytes[32] = { cps };
    size_t length = strlen(name);
    memcpy(bytes + 1, name, length);
    struct ble_gap_event event = { .type = BLE_GAP_EVENT_DISC,
        .disc = { .addr = { .type = type, .val = { address } }, .rssi = rssi,
            .data = bytes, .length_data = length + 1 } };
    s_callback(&event, s_arg);
}
static void advertise(uint8_t address, bool cps, const char *name)
{
    advertise_ex(address, 0, -40, cps, name);
}
static bool find_candidate(uint8_t first_addr, bridge_device_t *out)
{
    for (unsigned i = 0; i < BLE_SCAN_MAX_RESULTS; i++) {
        bridge_device_t device;
        if (ble_scanner_candidate((s_generation << 4) | i, &device) && device.addr[0] == first_addr) {
            if (out) *out = device;
            return true;
        }
    }
    return false;
}
static void extended_cps_uuids(void)
{
    ble_uuid32_t uuid32 = {.value = POWER_SERVICE_UUID};
    ble_uuid128_t uuid128 = {.value = {
        0xfb, 0x34, 0x9b, 0x5f, 0x80, 0, 0, 0x80, 0, 0x10, 0, 0, 0x18, 0x18, 0, 0,
    }};
    struct ble_hs_adv_fields fields = {.num_uuids32 = 1, .uuids32 = &uuid32};
    assert(adv_declares_cps(&fields));
    uuid32.value |= 0x00010000;
    assert(!adv_declares_cps(&fields));
    fields.num_uuids128 = 1;
    fields.uuids128 = &uuid128;
    assert(adv_declares_cps(&fields));
    uuid128.value[0] ^= 1;
    assert(!adv_declares_cps(&fields));
}

int main(void)
{
    extended_cps_uuids();
    assert(ble_scanner_start(8000) == ESP_OK);
    advertise(1, true, "");
    advertise(2, false, "Heart");
    advertise(3, true, "Same");
    advertise(4, true, "Same");
    advertise(1, false, "Meter");
    char text[3072];
    assert(ble_scanner_serialize_results(text, sizeof(text)));
    assert(!strstr(text, "Heart") && strstr(text, "Meter"));
    int count = 0;
    bridge_device_t device;
    uint32_t candidate = 0;
    for (unsigned i = 0; i < 12; i++) {
        if (ble_scanner_candidate((s_generation << 4) | i, &device)) {
            count++;
            candidate = (s_generation << 4) | i;
        }
    }
    assert(count == 3);
    assert(ble_scanner_serialize_results(text, 10) == 0);
    assert(ble_scanner_stop() == ESP_OK);
    assert(ble_scanner_candidate(candidate, &device));
    assert(device.bound && device.addr[0] != 0);
    assert(ble_scanner_start(8000) == ESP_OK);
    assert(!ble_scanner_candidate(candidate, &device));
    advertise(8, true, "");
    assert(ble_scanner_serialize_results(text, sizeof(text)) && strstr(text, "\"name\":\"\""));
    ble_scanner_stop();
    assert(ble_scanner_start(8000) == ESP_OK);
    advertise(21, false, "SplitName");
    advertise(22, false, "Background");
    advertise(21, true, "");
    assert(ble_scanner_serialize_results(text, sizeof(text)) && strstr(text, "SplitName"));
    for (unsigned i = 1; i <= BLE_SCAN_MAX_RESULTS; i++) advertise(i, true, "OtherCPS");
    assert(ble_scanner_serialize_results(text, sizeof(text)) && strstr(text, "\"truncated\":true"));
    assert(find_candidate(21, NULL) && !find_candidate(BLE_SCAN_MAX_RESULTS, NULL));
    ble_scanner_stop();

    /* identity 地址（type 2/3，RPA 场景）必须进入候选并保留原始类型。 */
    assert(ble_scanner_start(8000) == ESP_OK);
    advertise_ex(31, 2, -60, true, "IdPub");
    advertise_ex(32, 3, -60, true, "IdRnd");
    assert(ble_scanner_serialize_results(text, sizeof(text)));
    assert(strstr(text, "IdPub") && strstr(text, "IdRnd")
        && strstr(text, "\"addr_type\":2") && strstr(text, "\"addr_type\":3"));
    assert(find_candidate(31, NULL) && find_candidate(32, NULL));
    ble_scanner_stop();

    /* 完全没有 CPS 候选时回退列出有名字设备，declared=false，允许连接后验证。 */
    assert(ble_scanner_start(8000) == ESP_OK);
    advertise(41, false, "OldMeter");
    assert(ble_scanner_serialize_results(text, sizeof(text)) && !strstr(text, "OldMeter"));
    assert(!find_candidate(41, NULL));
    ble_scanner_stop();
    assert(ble_scanner_serialize_results(text, sizeof(text)));
    assert(strstr(text, "OldMeter") && strstr(text, "\"declared\":false"));
    bridge_device_t fallback;
    assert(find_candidate(41, &fallback) && fallback.name[0]);
    ble_scanner_stop();

    /* 12 个更强的非 CPS 噪声占满槽位后，CPS 仍要顶进列表。 */
    assert(ble_scanner_start(8000) == ESP_OK);
    for (unsigned i = 1; i <= BLE_SCAN_MAX_RESULTS; i++) advertise_ex(i, 0, -30, false, "Noise");
    advertise_ex(50, 0, -90, true, "WeakMeter");
    assert(ble_scanner_serialize_results(text, sizeof(text)));
    assert(strstr(text, "WeakMeter") && !strstr(text, "Noise"));
    ble_scanner_stop();

    puts("功率计扫描：CPS筛选/无名/同名隔离/双向分包合并/过期候选/容量提示/identity地址/非CPS回退/弱信号抢占通过");
    return 0;
}
