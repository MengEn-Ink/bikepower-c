/**
 * BikePower 全局配置常量
 * 由 MicroPython config.py 移植，保持 BLE UUID / 数据格式 / 阈值位级兼容。
 */
#pragma once

/* 独立只读遥测 UUID，按 NimBLE 小端格式；不加入运动广播。 */
#define BLE_TELEMETRY_UUID_BYTES(id) \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, (id), 0x10, 0x5a, 0x7a
#define BLE_TELEMETRY_INTERVAL_MS 1000

/* 与 ESP-IDF 标准绑定存储保持一致；仅校验，不迁移或擦除用户配置。 */
#define BLE_BOND_NVS_PARTITION "nvs"
#define BLE_BOND_NVS_NAMESPACE "nimble_bond"
#define BLE_BOND_NVS_OUR_SEC_PREFIX "our_sec_"
#define BLE_BOND_NVS_PEER_SEC_PREFIX "peer_sec_"
#define BLE_BOND_NVS_CCCD_PREFIX "cccd_sec_"
#define BLE_BOND_NVS_CSFC_PREFIX "csfc_sec_"
#define BLE_BOND_NVS_IRK_PREFIX "local_irk_"
#define BLE_BOND_NVS_RPA_PREFIX "rpa_rec_"
#define BLE_GATT_CHANGED_START_HANDLE 1
#define BLE_GATT_CHANGED_END_HANDLE UINT16_MAX
#define BLE_BOND_CACHE_NAMESPACE "ble_gatt_cache"
#define BLE_BOND_CACHE_LAYOUT_KEY "layout_sha"
#define BLE_BOND_CACHE_FORMAT_VERSION 1
#define BLE_BOND_CACHE_DIGEST_SIZE 32

/* 诊断日志开关：默认 off，prod 编译无任何额外日志；
 * diag sdkconfig 中 CONFIG_BIKEPOWER_DIAGNOSTIC_LOGS=y 开启。
 * 开启后输出 SC TX/ACK、订阅 restore、加密状态等诊断信息。 */
#ifndef CONFIG_BIKEPOWER_DIAGNOSTIC_LOGS
#define CONFIG_BIKEPOWER_DIAGNOSTIC_LOGS 0
#endif

// ===== 板型枚举 =====
// 新增板型：在此追加枚举值（保持 BOARD_TYPE_COUNT 末位），
// 并在 board_detect.c 的 s_board_desc[] 表里补一行即可，无需改动 led/button 等模块。
typedef enum {
    BOARD_GENERIC_C3,       // 通用 ESP32-C3 开发板（GPIO12 LED, GPIO9 按钮）
    BOARD_M5STAMP_C3,       // M5Stamp C3（GPIO2 SK6812 RGB LED, GPIO3 按钮）
    BOARD_TYPE_COUNT,       // 板型总数（哨兵，必须置于末尾）
} board_type_t;

// ===== LED 驱动类型 =====
typedef enum {
    LED_DRV_GPIO,           // 普通 GPIO 高低电平 LED
    LED_DRV_SK6812,         // SK6812 RGB LED（RMT 驱动）
} led_drv_t;

// ===== 普通 GPIO LED 极性 =====
typedef enum {
    LED_ACTIVE_LOW = 0,      // GPIO 输出低电平点亮
    LED_ACTIVE_HIGH = 1,     // GPIO 输出高电平点亮
} led_active_level_t;

// ===== 板型名称宏（用于固件包命名） =====
#define BOARD_NAME_GENERIC    "generic-c3"
#define BOARD_NAME_M5STAMP    "m5stamp-c3"

// ===== 通用 ESP32-C3 开发板引脚 =====
#define BTN_PIN_GENERIC       9      // BOOT 按钮，内置上拉，按下为低电平
#define LED_PIN_GENERIC       12     // 板载 D4 LED，低电平有效

// ===== M5Stamp C3 引脚 =====
#define BTN_PIN_M5STAMP       3      // 用户按钮 SW，内置上拉，按下为低电平
#define LED_PIN_M5STAMP       2      // SK6812 RGB LED 数据引脚

// ===== SK6812 RGB LED 配置（M5Stamp C3） =====
#define SK6812_NUM_LEDS       1      // 板载 1 颗 RGB LED
#define SK6812_T0H_NS        300     // 0 码高电平时间 ns
#define SK6812_T0L_NS        900     // 0 码低电平时间 ns
#define SK6812_T1H_NS        600     // 1 码高电平时间 ns
#define SK6812_T1L_NS        600     // 1 码低电平时间 ns
#define SK6812_RESET_US      80      // 复位低电平时间 us
#define SK6812_BRIGHTNESS    0x30    // LED全局亮度（0-0xFF）
// RMT 驱动配置
#define RMT_CLK_HZ           (10 * 1000 * 1000)  // RMT时钟频率：10MHz → 100ns分辨率
#define RMT_MEM_BLOCK_SYMBOLS 64    // RMT通道内存块大小
#define RMT_TX_QUEUE_DEPTH   1       // RMT发送队列深度

// ===== BLE GATT 服务 UUID（16-bit） =====
#define GAP_SERVICE_UUID           0x1800
#define POWER_SERVICE_UUID         0x1818
#define HR_SERVICE_UUID            0x180D
#define CSC_SERVICE_UUID           0x1816
#define RSC_SERVICE_UUID           0x1814
#define FTMS_SERVICE_UUID          0x1826
#define DIS_SERVICE_UUID           0x180A

// BikePower Config Service：规范 UUID 为 7a5a0000-4c7a-4f2a-9b3e-6d1f4a8c0b21。
// NimBLE 的 BLE_UUID128_INIT 按小端字节序接收，以下宏已按规范字符串反向排列。
#define BLE_CONFIG_SERVICE_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x00, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_META_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x01, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_CORE_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x02, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_PROFILE_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x03, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_RUNNING_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x04, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_LED_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x05, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_IDENTITY_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x06, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_CONTROL_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x07, 0x00, 0x5a, 0x7a
// DIS 身份覆盖特征 7a5a0008-…：读写厂商/型号/序列号/硬件/固件/软件版本覆盖值，
// 线格式见 components/bikepower_domain/include/device_identity.h。
#define BLE_CONFIG_DIS_PROFILE_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x08, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_BRIDGE_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x09, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_BRIDGE_BACKUP_1_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x0a, 0x00, 0x5a, 0x7a
#define BLE_CONFIG_BRIDGE_BACKUP_2_UUID_BYTES \
    0x21, 0x0b, 0x8c, 0x4a, 0x1f, 0x6d, 0x3e, 0x9b, \
    0x2a, 0x4f, 0x7a, 0x4c, 0x0b, 0x00, 0x5a, 0x7a

// ===== 特征值 UUID =====
#define POWER_CHAR_UUID            0x2A63
#define POWER_FEATURE_CHAR_UUID    0x2A65
#define HR_CHAR_UUID               0x2A37
#define CSC_CHAR_UUID              0x2A5B
#define CSC_FEATURE_CHAR_UUID      0x2A5C
#define RSC_MEASUREMENT_CHAR_UUID  0x2A53
#define RSC_FEATURE_CHAR_UUID      0x2A54
#define RSC_CONTROL_POINT_CHAR_UUID 0x2A55
#define RSC_OP_SET_CUMULATIVE_VALUE 1u
#define RSC_OP_RESPONSE_CODE 0x10u
#define RSC_RESULT_SUCCESS 1u
#define RSC_RESULT_NOT_SUPPORTED 2u
#define RSC_RESULT_INVALID_PARAM 3u
#define RSC_RESULT_OPERATION_FAILED 4u
#define RSC_ATT_ERR_PROCEDURE_IN_PROGRESS 0x80
#define RSC_ATT_ERR_CCCD_IMPROPERLY_CONFIGURED 0x81
#define RSC_CP_REQUEST_MAX 5u
#define SENSOR_LOCATION_CHAR_UUID  0x2A5D
#define FTMS_FEATURE_CHAR_UUID     0x2ACC
#define FTMS_CONTROL_POINT_CHAR_UUID 0x2AD9
#define FTMS_TREADMILL_CHAR_UUID   0x2ACD
#define FTMS_POWER_CHAR_UUID       0x2AD2
#define FTMS_STATUS_CHAR_UUID      0x2ADA
#define FTMS_POWER_RANGE_CHAR_UUID 0x2AD8
#define FTMS_SPEED_RANGE_CHAR_UUID 0x2AD4
#define DIS_MANUFACTURER_CHAR_UUID 0x2A29
#define DIS_MODEL_CHAR_UUID        0x2A24
#define DIS_FIRMWARE_CHAR_UUID     0x2A26
#define DIS_SERIAL_CHAR_UUID       0x2A25
#define DIS_HARDWARE_CHAR_UUID     0x2A27
#define DIS_SOFTWARE_CHAR_UUID     0x2A28

// ===== NVS 持久化 =====
#define NVS_NAMESPACE          "bikepower"
#define NVS_KEY_SNAPSHOT_0     "snapshot0"
#define NVS_KEY_SNAPSHOT_1     "snapshot1"
#define NVS_KEY_COMMIT_0       "commit0"
#define NVS_KEY_COMMIT_1       "commit1"
#define NVS_SAVE_LOCK_MS       100
#define BRIDGE_RECENT_WIRE_VERSION 1u
#define BRIDGE_RECENT_WIRE_LEN     8u
#define NVS_KEY_SCHEMA_VER     "sv"
#define NVS_KEY_BRIDGE         "bridge"
#define NVS_KEY_BRIDGE_RECENT  "brrecent"
#define NVS_KEY_POWER          "power"
#define NVS_KEY_CADENCE        "cadence"
#define NVS_KEY_MODE           "mode"
#define NVS_KEY_HEARTRATE      "hr"
#define NVS_KEY_HAS_USER_HR    "hashr"
#define NVS_KEY_POWER_FLOAT    "pfloat"
#define NVS_KEY_CADENCE_FLOAT  "cfloat"
#define NVS_KEY_HR_FLOAT       "hrfloat"
#define NVS_KEY_POWER_STEP     "pstep"
#define NVS_KEY_WEIGHT         "weight"
#define NVS_KEY_FTP            "ftp"
#define NVS_KEY_THR_HR         "thr_hr"
#define NVS_KEY_RIDE_TYPE      "ride"
#define NVS_KEY_CUSTOM_WKG_LO  "cwkglo"
#define NVS_KEY_CUSTOM_WKG_HI  "cwkghi"
#define NVS_KEY_CUSTOM_NAME    "cname"
#define NVS_KEY_DEVICE_NAME    "devname"
#define NVS_KEY_SPORT_PROFILE  "sport"
#define NVS_KEY_BROADCAST_MASK "bmask"
#define NVS_KEY_RUN_SPEED      "rspeed"
#define NVS_KEY_RUN_PACE_FLOAT "rpacef"
#define NVS_KEY_RUN_CADENCE    "rcad"
#define NVS_KEY_RUN_CAD_FLOAT  "rcadf"
#define NVS_KEY_RUN_MODE       "rmode"
#define NVS_KEY_RUN_PACER      "rpacer"
#define NVS_KEY_RUN_PACE_LO    "rplo"
#define NVS_KEY_RUN_PACE_HI    "rphi"
#define NVS_KEY_RUN_CUSTOM_NAME "rcname"
#define NVS_KEY_LED_SILENT     "ledsil"
#define NVS_KEY_LED_WAIT_MODE  "ledwm"
#define NVS_KEY_LED_WAIT_COLOR "ledwc"
#define NVS_KEY_LED_CONN_MODE  "ledconm"
#define NVS_KEY_LED_CONN_COLOR "ledconc"
#define NVS_KEY_LED_WIFI_MODE  "ledwifim"
#define NVS_KEY_LED_WIFI_COLOR "ledwific"
#define NVS_KEY_LED_CONFIRM_MODE  "ledcfm"
#define NVS_KEY_LED_CONFIRM_COLOR "ledcfc"
#define NVS_KEY_LED_ERROR_MODE    "lederrm"
#define NVS_KEY_LED_ERROR_COLOR   "lederrc"
#define NVS_TEMPLATE_NAMESPACE    "ble_tpl"
#define NVS_IDENTITY_NAMESPACE    "bp_ident"  // DIS 身份覆盖（独立命名空间，不参与配置 schema 迁移）
#define NVS_IDENTITY_KEY          "dis"
#define NVS_TEMPLATE_KEY_PREFIX   "tpl"

// ===== BLE 连接与广播 =====
#define BLE_DOWNSTREAM_MAX          2
#define BLE_UPSTREAM_MAX            1
#define BLE_TOTAL_CONNECTIONS       (BLE_DOWNSTREAM_MAX + BLE_UPSTREAM_MAX)
#define BLE_CCCDS_PER_BOND          12
#define BLE_ADVERTISING_INTERVAL_MS  100    // 广播间隔
#define BLE_NOTIFY_INTERVAL_MS       1000   // 通知间隔
#define BLE_RETRY_TICKS              100    // BLE 启动失败重试节拍数（每拍50ms → 5s）
#define BLE_NOTIFY_LOCK_WAIT_MS      10     // 通知互斥锁短等待上限：锁持有为微秒级，避免阻塞 NimBLE 任务
#define BLE_INDICATION_QUEUE_SIZE    8
#define BLE_NOTIFY_SUBSCRIPTION_MAX   12
#define BLE_SCAN_DEFAULT_MS          8000   // 模板库扫描附近 BLE 设备的默认时长
#define BLE_SCAN_MAX_RESULTS         12     // 扫描结果缓存上限，避免配网态占用过多内存
#define BLE_SCAN_INTERVAL_MS         60
#define BLE_SCAN_WINDOW_MS           30
#define BLE_BRIDGE_TEST_MS           30000u
#define BLE_BRIDGE_CONNECT_MS        8000u
#define BLE_BRIDGE_DISCOVER_MS       10000u
#define BLE_BRIDGE_FIRST_SAMPLE_MS   10000u
#define BLE_BRIDGE_NO_SAMPLE_MS      5000u
// 订阅无新样本时启用可读测量的兜底，轮询间隔必须短于样本有效期。
#define BLE_BRIDGE_PUSH_GRACE_MS     4000u
#define BLE_BRIDGE_SAMPLE_READ_MS    1000u
#define BLE_BRIDGE_CCCD_NOTIFY       0x01u
#define BLE_BRIDGE_CCCD_INDICATE     0x02u
#define BLE_BRIDGE_CONN_SCAN_ITVL_MS   30   // 直连发现功率计的扫描节拍（0.625ms/单位换算在调用处）
#define BLE_BRIDGE_CONN_SCAN_WINDOW_MS 30   // 与节拍相等 = 持续扫描，缩短已绑定设备的发现时间
#define BLE_BRIDGE_DISCOVERY_RETRIES  4    // 同一条连接上发现服务失败后的原地重试次数，避免断开重连
#define BLE_BRIDGE_DISCOVERY_RETRY_MS 200  // 原地重试间隔
#define BLE_BRIDGE_CPS_INPUT_MAX     64
#define BLE_BRIDGE_DIAG_INTERVAL_MS 1000u
#define BLE_SCAN_READ_TIMEOUT_MS     10000  // 连接外部设备读取 DIS 的最长等待时间
#define DEVICE_ANALYSIS_SAMPLE_MS    9000   // 外部运动设备短时连接采样窗口
// 主广播预算：flags(3) + 部分 UUID 列表(8) + FTMS Service Data(7) + 名字头(2)。
// 名字最多 11 字节，按 UTF-8 边界截断；完整名走 scan response。
#define BLE_ADV_NAME_MAX_LEN         11
#define BLE_CONFIG_CONTROL_BUF_SIZE  16
#define BLE_CONFIG_INITIAL_REVISION  1

// ===== FTMS 控制点 OpCode（协议码，0x2AD9 写入/响应） =====
#define FTMS_OP_REQUEST_CONTROL   0x00
#define FTMS_OP_RESET             0x01
#define FTMS_OP_SET_TARGET_SPEED  0x02
#define FTMS_OP_SET_TARGET_POWER  0x05
#define FTMS_OP_START_RESUME      0x07
#define FTMS_OP_STOP_PAUSE        0x08
#define FTMS_OP_RESPONSE_CODE     0x80
// ===== FTMS 控制点 Result Code（响应结果） =====
#define FTMS_RESULT_SUCCESS       0x01
#define FTMS_RESULT_NOT_SUPPORTED 0x02
#define FTMS_RESULT_INVALID_PARAM 0x03
#define FTMS_RESULT_OPERATION_FAILED 0x04
#define FTMS_RESULT_CONTROL_NOT_PERMITTED 0x05
#define FTMS_ATT_ERR_PROCEDURE_IN_PROGRESS 0x80
#define FTMS_ATT_ERR_CCCD_IMPROPERLY_CONFIGURED 0x81
#define FTMS_CP_BUF_SIZE          20     // FTMS控制点接收缓冲区大小（字节）

// ===== FTMS Fitness Machine Status OpCode（0x2ADA 通知） =====
// Status OpCode 与 Control Point OpCode 是两套独立编号，不得直接镜像。
#define FTMS_STATUS_RESET                    0x01
#define FTMS_STATUS_STOPPED_PAUSED_BY_USER   0x02
#define FTMS_STATUS_STARTED_RESUMED_BY_USER  0x04

// ===== 应用事件队列 =====
#define APP_EVENT_QUEUE_LEN          16
#define BUTTON_EVENT_QUEUE_LEN        8
#define BUTTON_EDGE_RESERVE           2
#define BUTTON_IDLE_POLL_MS        1000
#define BUTTON_HEALTH_TIMEOUT_MS   3000
#define MAIN_HEARTBEAT_INTERVAL_TICKS 200   // 主循环心跳日志间隔：200*50ms=10s

// ===== FreeRTOS 任务配置（栈大小/优先级） =====
#define TASK_STACK_BTN          2560   // 按钮任务栈大小（字节）
#define TASK_PRIO_BTN           5      // 按钮任务调度优先级
#define TASK_STACK_LED          2048   // LED任务栈大小（字节）
#define TASK_PRIO_LED           3      // LED任务调度优先级
#define TASK_STACK_DNS          3072   // Captive Portal DNS 任务栈大小（字节）
#define TASK_STACK_HTTPD        12288  // HTTP服务器任务栈大小（字节），BLE扫描/分析handler需大栈空间
#define TASK_PRIO_NET           5      // 网络辅助任务调度优先级

// ===== 按钮时间阈值（毫秒） =====
#define SHORT_PRESS_MS         500
#define WIFI_BTN_HOLD_MS       2000
#define CONFIRM_WINDOW_MS      3000
#define BTN_AUTO_REPEAT_MS     200
#define BTN_POLL_MS            20     // 按下保持期间的轮询间隔
#define BTN_DEBOUNCE_MS        30     // 边沿去抖时间

// ===== LED 闪烁间隔（毫秒） =====
#define LED_BLINK_SLOW_MS      1000
#define LED_BLINK_FAST_MS      200
#define LED_BLINK_WIFI_MS      3000
#define LED_TICK_MS            20     // LED 任务节拍，累加判断闪烁相位

// ===== WiFi AP 热点 =====
// 热点名规则：WIFI_SSID_PREFIX + BT MAC 低 2 字节的 4 位大写 hex，与 BLE 名后缀同源，
// 例如 BLE 名 BP_3AEE 的板对应热点 BPW_3AEE，便于用户一眼对应同一台设备。
#define WIFI_SSID_PREFIX       "BPW_"
#define WIFI_SSID_FORMAT       WIFI_SSID_PREFIX "%02X%02X"
#define WIFI_PASSWORD          "12345678"
#define WIFI_AP_CHANNEL        1
#define WIFI_PORT              80
#define WIFI_SHUTDOWN_MS       300000
// 测试镜像放宽配网窗口：RF 全量校准导致 AP 启动慢，倍数在使用处叠加，避免常量出现两个取值。
// HTTP 任务独占同一静态序列化区，容量包含 JSON 转义和结尾空字符。
#define WIFI_JSON_STATE_CAPACITY   8192
#define WIFI_JSON_RUNTIME_CAPACITY 4096
#define WIFI_JSON_SCAN_CAPACITY    3072
#define WIFI_PORTAL_CHECK_INTERVAL_US  1000000  // 配网门户超时检查周期（每秒）
#define WIFI_PORTAL_REBOOT_DELAY_SEC  5         // 保存并关闭 WiFi 前的收尾等待时间（历史命名保留）
#define WIFI_MAX_STA_CONN      2        // SoftAP最大连接客户端数
#define HTTP_MAX_BODY_LEN      4096     // HTTP请求体最大长度（字节）
#define HTTP_RECV_TIMEOUT_RETRIES 3
#define HTTP_SOCKET_TIMEOUT_SEC  1
#define HTTP_BODY_TIMEOUT_MS     5000
#define HTTP_MAX_URI_HANDLERS  30       // HTTP服务器最大URI路由数（含 Captive Portal 探测端点 + 配置接口）
#define HTTP_MAX_OPEN_SOCKETS  7        // HTTP服务器最大并发 socket 数

// ===== Captive Portal =====
#define CAPTIVE_PORTAL_HOST    "192.168.4.1"  // SoftAP 网关 IP，DNS 劫持目标 + 重定向 Location 主机
#define CAPTIVE_PORTAL_API_PATH "/.well-known/captive-portal"
#define CAPTIVE_PORTAL_IP_A    192
#define CAPTIVE_PORTAL_IP_B    168
#define CAPTIVE_PORTAL_IP_C    4
#define CAPTIVE_PORTAL_IP_D    1
#define DNS_SERVER_PORT        53       // Captive Portal DNS 监听端口
#define DNS_PACKET_MAX_LEN     512      // DNS over UDP 标准报文上限
#define DNS_ANSWER_TTL_SEC     10       // 短 TTL，退出配网后客户端可尽快恢复正常解析
#define DNS_STOP_POLL_MS       10       // 停止 DNS 任务时的轮询间隔
#define DNS_STOP_MAX_POLLS     20
#define DNS_RECV_TIMEOUT_MS    100
#define DNS_RECV_RETRY_MS       100

// ===== 射频软切换（radio_ctrl，毫秒） =====
#define RADIO_BLE_RELEASE_WAIT_MS  200   // 停 BLE 后留给控制器释放射频的时间
#define RADIO_BLE_REBUILD_GRACE_MS 1500  // 布局变更后等待对端自行断开的宽限，超时由设备主动断开
#define RADIO_RESTART_DELAY_MS     1000  // 失败兜底 esp_restart 前的等待
#define BLE_STOP_LOCK_WAIT_MS      100   // 停 BLE 等待通知回调退出的最大时间
#define BLE_SCAN_LOCK_WAIT_MS      5     // BLE 扫描回调等待扫描结果锁的最大时间

// ===== 功率/踏频/心率范围、调功步进、默认值 =====
// 单一事实源：以下领域常量统一在 domain_config.h 定义，本头直接引入避免两处 drift。
// POWER_MIN/MAX、CADENCE_MIN/MAX、HR_MIN/MAX、POWER_STEP_W、
// DEFAULT_POWER/CADENCE/HEARTRATE 均来自 domain_config.h。
#include "domain_config.h"

// ===== 设备信息 =====
// 出厂 BLE 名规则：DEVICE_NAME_PREFIX + eFuse BT MAC 低 2 字节的 4 位大写 hex，
// 例如 BLE 地址 10:20:BA:CC:3A:EE → "BP_3AEE"。7 字符可完整放进主广播包（31 字节），
// 不再依赖 BLE_ADV_NAME_MAX_LEN 截断；显式 devname（配置服务/门户写入）优先级更高。
#define DEVICE_NAME_PREFIX   "BP_"
#define DEVICE_NAME_FORMAT   DEVICE_NAME_PREFIX "%02X%02X"
#define DEVICE_NAME          "BikePower"
#define DEVICE_MANUFACTURER  "BikePower"
#define DEVICE_MODEL         "ESP32-C3"
#define DEVICE_SERIAL_PREFIX "BP-"
#define DEVICE_SERIAL_MAC_LEN 6
#define DEVICE_SERIAL_FORMAT DEVICE_SERIAL_PREFIX "%02X%02X%02X%02X%02X%02X"
#define FIRMWARE_VERSION     "4.5.3"
#define FIRMWARE_STABLE_VERSION "4.0.0"
#define FIRMWARE_FIX_VERSION    "4.5.3"

#ifndef BIKEPOWER_GIT_SHA
#define BIKEPOWER_GIT_SHA "nogit"
#endif

#ifndef BIKEPOWER_BUILD_TIME
#define BIKEPOWER_BUILD_TIME "unknown"
#endif

// ===== 看门狗 =====
#define WDT_TIMEOUT_MS       5000
#define LIFECYCLE_TIMEOUT_MS 15000

// ===== 低内存监控（无 GC，80KB 健康线 + 20KB 严重告警） =====
#define HEAP_WARN_BYTES      81920
#define HEAP_CRIT_BYTES      20480
