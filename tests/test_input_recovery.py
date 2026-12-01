#!/usr/bin/env python3
"""编译生产按钮队列与生命周期监督，验证边沿预留、溢出和迟到超时。"""
from pathlib import Path
import subprocess
import tempfile
from check_wifi_done_contract import extract_function
ROOT=Path(__file__).resolve().parents[1]

BUTTON=r'''
#include <stdbool.h>
#include <assert.h>
#include <stdatomic.h>
#include <stdio.h>
#include "bikepower_config.h"
#include "app_events.h"
typedef struct {app_evt_t event;uint32_t timestamp_ms,press_id;} button_input_t;
typedef int QueueHandle_t;
#define pdTRUE 1
#define TAG "BTN"
#define ESP_LOGW(...) ((void)0)
static QueueHandle_t s_button_queue=1;
static atomic_bool s_overflow;
static atomic_uint_least32_t s_heartbeat;
static uint32_t s_press_id=7,now;
static unsigned count;
static button_input_t q[BUTTON_EVENT_QUEUE_LEN];
static uint32_t now_ms(void){return now;}
static unsigned uxQueueSpacesAvailable(int queue){(void)queue;return BUTTON_EVENT_QUEUE_LEN-count;}
static int xQueueSend(int queue,const void *input,int wait){(void)queue;(void)wait;if(count==BUTTON_EVENT_QUEUE_LEN)return 0;q[count++]=*(const button_input_t*)input;return 1;}
static int xQueueReceive(int queue,void *input,int wait){(void)queue;(void)wait;if(!count)return 0;*(button_input_t*)input=q[0];for(unsigned i=1;i<count;i++)q[i-1]=q[i];count--;return 1;}
static void xQueueReset(int queue){(void)queue;count=0;}
'''
BUTTON_MAIN=r'''
int main(void){
 post(APP_EVT_BTN_DOWN,0);
 for(unsigned i=0;i<100;i++)post(APP_EVT_BTN_REPEAT,600+i*200);
 assert(count==BUTTON_EVENT_QUEUE_LEN-BUTTON_EDGE_RESERVE);
 post(APP_EVT_BTN_UP,2400);assert(!button_take_overflow());
 button_input_t value;assert(button_poll(&value)&&value.event.type==APP_EVT_BTN_DOWN&&value.press_id==7);
 while(count>1)button_poll(&value);
 assert(button_poll(&value)&&value.event.type==APP_EVT_BTN_UP&&value.event.data==2400);
 for(unsigned i=0;i<BUTTON_EVENT_QUEUE_LEN+1;i++)post(APP_EVT_BTN_DOWN,0);
 assert(button_take_overflow()&&!button_poll(&value));
 atomic_store(&s_heartbeat,1000);assert(button_is_healthy(3999)&&!button_is_healthy(4000));
 assert(button_is_healthy(999));
 atomic_store(&s_heartbeat,UINT32_MAX-1000);assert(button_is_healthy(500));
 puts("PASS生产按钮：REPEAT预留边沿、DOWN/UP保留、溢出重同步与健康deadline");
}
'''
GUARD=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#define ESP_OK 0
#define LIFECYCLE_TIMEOUT_MS 15000
#define TAG "RECOVERY"
static void test_log(const char *tag,const char *format,...){(void)tag;(void)format;}
#define ESP_LOGE(...) test_log(__VA_ARGS__)
typedef void* esp_timer_handle_t;
typedef struct {void(*callback)(void*);const char *name;} esp_timer_create_args_t;
static esp_timer_handle_t s_timer;
static unsigned s_depth;
static const char *s_operation;
static int64_t s_deadline,now;
static int s_lock;
#define portENTER_CRITICAL(l) ((void)(l))
#define portEXIT_CRITICAL(l) ((void)(l))
static unsigned resets,starts,stops;
static int create_error,start_error;
static int64_t esp_timer_get_time(void){return now;}
static void esp_restart(void){resets++;}
static int esp_timer_create(const esp_timer_create_args_t *args,esp_timer_handle_t *timer){assert(args->callback);if(!create_error)*timer=(void*)1;return create_error;}
static int esp_timer_start_once(esp_timer_handle_t t,uint64_t duration){assert(t&&duration==15000000);starts++;return start_error;}
static int esp_timer_stop(esp_timer_handle_t t){assert(t);stops++;return 0;}
'''
GUARD_MAIN=r'''
int main(void){
 create_error=1;assert(!recovery_guard_begin("test")&&!s_depth);create_error=0;
 start_error=1;assert(!recovery_guard_begin("test")&&!s_depth);start_error=0;
 assert(recovery_guard_begin("outer"));now=1000000;assert(recovery_guard_begin("inner")&&s_depth==2);
 recovery_guard_end();assert(s_depth==1&&!stops);
 now=14999999;recover_timeout(NULL);assert(!resets);now=15000000;recover_timeout(NULL);assert(resets==1);
 recovery_guard_end();recover_timeout(NULL);assert(resets==1&&stops==1);
 now=16000000;assert(recovery_guard_begin("new"));recover_timeout(NULL);assert(resets==1);
 recovery_guard_end();puts("PASS生命周期监督：嵌套不延期、超时复位、失败保护、取消/迟到回调不误复位");
}
'''

def functions(text,names):
 return '\n'.join(prefix+' '+extract_function(text,name) for name,prefix in names)
def main():
 button=(ROOT/'main/button.c').read_text(encoding='utf8')
 guard=(ROOT/'main/recovery_guard.c').read_text(encoding='utf8')
 bp=functions(button,[('post','static void'),('button_poll','bool'),('button_take_overflow','bool'),('button_is_healthy','bool')])
 gp=functions(guard,[('recover_timeout','static void'),('recovery_guard_begin','bool'),('recovery_guard_end','void')])
 with tempfile.TemporaryDirectory(prefix='bp-input-recovery-') as tmp:
  folder=Path(tmp)
  for name,body in [('button',BUTTON+bp+BUTTON_MAIN),('guard',GUARD+gp+GUARD_MAIN)]:
   path=folder/(name+'.c');path.write_text(body,encoding='utf8');exe=folder/name
   subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
    '-I',str(ROOT/'main'),'-I',str(ROOT/'components/bikepower_domain/include'),str(path),'-o',str(exe)],check=True)
   subprocess.run([str(exe)],check=True)
if __name__=='__main__':main()
