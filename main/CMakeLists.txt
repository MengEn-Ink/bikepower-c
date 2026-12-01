idf_component_register(
    SRCS "app_main.c"
         "ble_bikepower.c"
         "nimble_adapter.c"
         "ble_bond_cache.c"
         "ble_config_service.c"
         "ble_telemetry_service.c"
         "device_telemetry_runtime.c"
         "ble_scanner.c"
         "ble_power_bridge.c"
         "bridge_runtime.c"
         "app_state.c"
         "button.c"
         "led.c"
         "board_detect.c"
         "nvs_store.c"
         "persistent_store.c"
         "device_identity_store.c"
         "radio_ctrl.c"
         "recovery_guard.c"
         "wifi_portal.c"
         "captive_portal.c"
    INCLUDE_DIRS "."
    REQUIRES nvs_flash bt esp_timer esp_driver_gpio esp_system
             esp_wifi esp_event esp_netif esp_http_server bikepower_domain
             esp_driver_rmt json mbedtls
)

# 私有 NimBLE ABI 只暴露给 adapter，其他应用文件不得访问。
idf_component_get_property(BT_COMPONENT_DIR bt COMPONENT_DIR)
set_source_files_properties("nimble_adapter.c" PROPERTIES INCLUDE_DIRECTORIES
    "${BT_COMPONENT_DIR}/host/nimble/nimble/nimble/host/src")

# ===== web 静态资源内联（v3.2.0 前后端分离） =====
# 把 main/web/{index.html,app.css,app.js} 合并为单一内联 HTML，输出 web_index_html.h
# 由 scripts/inline_static.py 在编译时生成，wifi_portal.c 通过 #include 引用。
# iOS Captive Portal WebView 不能加载外部 .css/.js，必须内联。
# 注意：add_custom_command 必须放在 idf_component_register 之后，
#       否则 ESP-IDF 在 component_get_requirements 阶段会报 "command is not scriptable"。
set(GENERATED_WEB_DIR "${CMAKE_CURRENT_BINARY_DIR}/generated")
file(MAKE_DIRECTORY ${GENERATED_WEB_DIR})
set(GENERATED_WEB_HEADER "${GENERATED_WEB_DIR}/web_index_html.h")

find_package(Python3 REQUIRED COMPONENTS Interpreter)
add_custom_command(
    OUTPUT ${GENERATED_WEB_HEADER}
    COMMAND ${Python3_EXECUTABLE} ${CMAKE_SOURCE_DIR}/scripts/inline_static.py
            --web-dir ${CMAKE_CURRENT_LIST_DIR}/web
            --output ${GENERATED_WEB_HEADER}
            --report
    DEPENDS ${CMAKE_CURRENT_LIST_DIR}/web/index.html
            ${CMAKE_CURRENT_LIST_DIR}/web/app.css
            ${CMAKE_CURRENT_LIST_DIR}/web/app.js
            ${CMAKE_SOURCE_DIR}/scripts/inline_static.py
            ${CMAKE_SOURCE_DIR}/scripts/vendor/rjsmin.py
    COMMENT "Inlining web static resources -> web_index_html.h"
    VERBATIM
)
add_custom_target(web_index_html DEPENDS ${GENERATED_WEB_HEADER})

# 把生成目录加入 include 路径，wifi_portal.c 才能 #include "web_index_html.h"
target_include_directories(${COMPONENT_LIB} PRIVATE ${GENERATED_WEB_DIR})
# 让 COMPONENT_LIB 依赖生成步骤（保证编译前先生成头文件）
add_dependencies(${COMPONENT_LIB} web_index_html)

option(PORTAL_TEST_AUTO_CONFIG "测试用：启动自动触发配网（正式发版保持 OFF）" OFF)
if(PORTAL_TEST_AUTO_CONFIG)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE PORTAL_TEST_AUTO_CONFIG)
    message(STATUS "PORTAL_TEST_AUTO_CONFIG=ON（测试固件，启动自动配网）")
endif()

if(DEFINED BIKEPOWER_SOURCE_GIT_SHA)
    if(NOT BIKEPOWER_SOURCE_GIT_SHA STREQUAL "nogit")
        string(LENGTH "${BIKEPOWER_SOURCE_GIT_SHA}" BIKEPOWER_SHA_LENGTH)
        if(NOT BIKEPOWER_SHA_LENGTH EQUAL 40 OR
           NOT BIKEPOWER_SOURCE_GIT_SHA MATCHES "^[0-9a-f]+$")
            message(FATAL_ERROR "BIKEPOWER_SOURCE_GIT_SHA 必须是完整的源提交 SHA")
        endif()
    endif()
    string(SUBSTRING "${BIKEPOWER_SOURCE_GIT_SHA}" 0 7 BIKEPOWER_GIT_SHA)
else()
    execute_process(
        COMMAND git -C ${CMAKE_SOURCE_DIR} rev-parse --short=7 HEAD
        OUTPUT_VARIABLE BIKEPOWER_GIT_SHA
        OUTPUT_STRIP_TRAILING_WHITESPACE
        ERROR_QUIET
    )
endif()
if(NOT BIKEPOWER_GIT_SHA)
    set(BIKEPOWER_GIT_SHA "nogit")
endif()
target_compile_definitions(${COMPONENT_LIB} PRIVATE BIKEPOWER_GIT_SHA="${BIKEPOWER_GIT_SHA}")
message(STATUS "BIKEPOWER_GIT_SHA=${BIKEPOWER_GIT_SHA}")

string(TIMESTAMP BIKEPOWER_BUILD_TIME "%Y-%m-%d")
target_compile_definitions(${COMPONENT_LIB} PRIVATE BIKEPOWER_BUILD_TIME="${BIKEPOWER_BUILD_TIME}")
message(STATUS "BIKEPOWER_BUILD_TIME=${BIKEPOWER_BUILD_TIME}")
