#!/usr/bin/env python3
"""生产配置兼容与配网按钮回归；不修改实板配置。"""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = ROOT / 'components/bikepower_domain'

SNAPSHOT = r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "config_snapshot.h"
static void crc(uint8_t *b,size_t n){
 uint8_t c[CONFIG_SNAPSHOT_MAX_LEN];memcpy(c,b,12);memcpy(c+12,b+16,n-16);
 uint32_t v=config_snapshot_crc(c,n-4);for(int i=0;i<4;i++)b[12+i]=(uint8_t)(v>>(8*i));
}
int main(void){
 config_data_t c,d;device_identity_t id,di;uint32_t generation;
 config_store_defaults(&c);device_identity_defaults(&id);
 c.power=333;c.cadence=99;c.power_step=35;c.led.silent=1;
 strcpy(c.device_name,"BP_KEEP");strcpy(id.fields[0],"KeepIdentity");
 c.bridge.source=BRIDGE_SOURCE_REAL;c.bridge.device_count=1;
 c.bridge.devices[0].bound=1;c.bridge.devices[0].addr[5]=1;strcpy(c.bridge.devices[0].name,"SavedMeter");
 uint8_t b[CONFIG_SNAPSHOT_MAX_LEN];size_t n=config_snapshot_encode(&c,&id,123,b,sizeof(b));assert(n);
 for(int schema=14;schema<=CONFIG_VERSION;schema++){
  b[16]=(uint8_t)schema;crc(b,n);
  assert(config_snapshot_decode(b,n,&d,&di,&generation));
  assert(d.schema_ver==CONFIG_VERSION&&d.power==333&&d.cadence==99&&d.power_step==35);
  assert(!strcmp(d.device_name,"BP_KEEP")&&!strcmp(di.fields[0],"KeepIdentity"));
  assert(d.bridge.source==BRIDGE_SOURCE_REAL&&d.bridge.device_count==1&&generation==123);
 }
 b[16]=99;crc(b,n);memset(&d,0x55,sizeof(d));config_data_t before=d;
 assert(!config_snapshot_decode(b,n,&d,&di,&generation));assert(!memcmp(&d,&before,sizeof(d)));
 char json[CONFIG_JSON_MAX_LEN];assert(config_store_serialize(&c,json,sizeof(json)));
 assert(!strstr(json,"cycling_speed")&&!strstr(json,"cycling_wheel"));
 assert(config_store_deserialize("{\"schema_ver\":15,\"power\":333,\"bridge_devices\":[],\"cycling_speed_x100\":4500}",&d));
 assert(d.power==333&&d.schema_ver==CONFIG_VERSION);
 puts("PASS schema14/15快照保留配置与身份、未知版本拒绝、删除速度字段兼容旧JSON");
}
'''
STATE = r'''
#include <assert.h>
#include <stdio.h>
#include "app_state.h"
#include "led.h"
static uint32_t now;static int starts;
int64_t esp_timer_get_time(void){return (int64_t)now*1000;}
void led_apply_scene(led_scene_t scene,const led_config_t *c){(void)scene;(void)c;}
static void wifi(void){starts++;}
static void evt(app_evt_type_t t,int v){app_evt_t e={.type=t,.data=v};app_state_handle_event(&e);}
int main(void){
 power_engine_t e;power_engine_init(&e);app_state_init(&e);app_state_set_wifi_trigger(wifi);
 evt(APP_EVT_BTN_DOWN,0);evt(APP_EVT_BTN_UP,2200);assert(app_state_get()==ST_WIFI_CONFIRM);
 now=5000;evt(APP_EVT_BTN_DOWN,0);assert(starts==0);assert(app_state_get()==ST_BLE_ACTIVE);
 evt(APP_EVT_BTN_UP,100);
 evt(APP_EVT_BTN_DOWN,0);evt(APP_EVT_BTN_UP,2200);now+=100;
 evt(APP_EVT_BTN_DOWN,0);assert(starts==1&&app_state_get()==ST_WIFI_CONFIG);
 int base=e.base_power;evt(APP_EVT_BTN_UP,100);assert(e.base_power==base);
 evt(APP_EVT_BTN_DOWN,0);evt(APP_EVT_BTN_UP,100);assert(e.base_power==base-e.power_step);
 base=e.base_power;evt(APP_EVT_BTN_DOWN,0);evt(APP_EVT_BTN_REPEAT,600);evt(APP_EVT_BTN_UP,800);
 assert(e.base_power==base+e.power_step&&starts==1);
 base=e.base_power;evt(APP_EVT_BTN_DOWN,0);evt(APP_EVT_BTN_REPEAT,2200);evt(APP_EVT_BTN_UP,2400);
 assert(e.base_power==base+e.power_step&&starts==1&&app_state_get()==ST_WIFI_CONFIG);
 power_engine_set_sport_profile(&e,SPORT_PROFILE_RUNNING);int speed=e.running.speed_x100_kmh;
 evt(APP_EVT_BTN_DOWN,0);evt(APP_EVT_BTN_UP,100);assert(e.running.speed_x100_kmh<speed);
 power_engine_set_sport_profile(&e,SPORT_PROFILE_CYCLING);e.bridge.source=BRIDGE_SOURCE_REAL;base=e.base_power;
 evt(APP_EVT_BTN_DOWN,0);evt(APP_EVT_BTN_UP,100);assert(e.base_power==base);
 app_state_init(&e);e.bridge.source=BRIDGE_SOURCE_SIMULATED;now=10000;
 app_evt_t down={.type=APP_EVT_BTN_DOWN}, up={.type=APP_EVT_BTN_UP,.data=2200};
 app_state_handle_button(&down,now,1);
 app_state_handle_button(&up,now,1);assert(app_state_get()==ST_WIFI_CONFIRM);
 now=15000;app_state_handle_button(&down,11000,2);assert(starts==1&&app_state_get()==ST_BLE_ACTIVE);
 base=e.base_power;up.data=100;
 app_state_handle_button(&up,now,99);assert(e.base_power==base);
 app_state_handle_button(&down,now,3);app_state_handle_button(&up,now,2);assert(e.base_power==base);
 app_state_handle_button(&up,now,3);assert(e.base_power==base-e.power_step);
 puts("PASS 配网短/长按、确认释放不误调、跑步/桥接边界、迟到/错代次和确认过期");
}
'''

def main():
 with tempfile.TemporaryDirectory(prefix='bp-candidate-stability-') as tmp:
  folder=Path(tmp)
  for header in ('esp_err.h','esp_timer.h','esp_log.h'):
   (folder/header).write_text('#pragma once\n#include <stdint.h>\ntypedef int esp_err_t;\n#include <stdarg.h>\nstatic inline void audit_log(const char *tag,const char *fmt,...){(void)tag; (void)fmt;}\n#define ESP_LOGI(...) audit_log(__VA_ARGS__)\n#define ESP_LOGW(...) audit_log(__VA_ARGS__)\n#define ESP_LOGE(...) audit_log(__VA_ARGS__)\nint64_t esp_timer_get_time(void);\n')
  for name,body,extra in [('snapshot',SNAPSHOT,[]),('state',STATE,[ROOT/'main/app_state.c'])]:
   src=folder/(name+'.c');src.write_text(body,encoding='utf-8');binary=folder/name
   subprocess.run(['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
    '-I',str(folder),'-I',str(ROOT/'main'),'-I',str(DOMAIN/'include'),str(src),
    *map(str,extra),*map(str,sorted(DOMAIN.glob('*.c'))),'-lm','-o',str(binary)],check=True)
   subprocess.run([str(binary)],check=True)
if __name__=='__main__':main()
