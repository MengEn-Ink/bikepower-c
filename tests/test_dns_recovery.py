#!/usr/bin/env python3
"""生产DNS任务与生命周期回归，不打开网络或设备热点。"""
from pathlib import Path
import subprocess
import tempfile
from check_wifi_done_contract import extract_function
ROOT=Path(__file__).resolve().parents[1]
PRE=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <sys/time.h>
#include "bikepower_config.h"
#define ESP_OK 0
#define ESP_FAIL -1
#define ESP_ERR_INVALID_STATE 3
#define pdPASS 1
#define pdMS_TO_TICKS(x) (x)
#define ESP_LOGI(...) ((void)0)
#define ESP_LOGW(...) ((void)0)
#define ESP_LOGE(...) ((void)0)
typedef int esp_err_t;
typedef void* TaskHandle_t;
static atomic_int s_dns_sock=-1;
static atomic_bool s_dns_running,s_dns_stop;
static TaskHandle_t s_dns_task;
static int socket_error,bind_error,timeout_error,task_error;
static bool drain=true;
static unsigned opened,closed,sent,packet_index,retry_delays;
static void(*task_cb)(void*);static void* task_arg;
static int test_socket(int a,int b,int c){(void)a;(void)b;(void)c;opened++;return socket_error?-1:5;}
static int test_bind(int fd,const struct sockaddr *a,socklen_t n){assert(fd==5);(void)a;(void)n;return bind_error?-1:0;}
static int test_setsockopt(int fd,int level,int option,const void *v,socklen_t n){assert(fd==5);(void)level;(void)v;(void)n;return option==SO_RCVTIMEO && timeout_error?-1:0;}
static int test_close(int fd){assert(fd==5);closed++;return 0;}
static int test_recvfrom(int fd,void *buf,size_t size,int flags,struct sockaddr *addr,socklen_t *length){
 assert(fd==5&&size>=25);(void)flags;(void)addr;*length=sizeof(struct sockaddr_in);
 if(packet_index==0){packet_index++;errno=EIO;return -1;}
 if(packet_index>=3){atomic_store(&s_dns_stop,true);errno=EAGAIN;return -1;}
 uint8_t packet[]={0,1,1,0,0,1,0,0,0,0,0,0,1,'a',0,0,1,0,1};
 if(packet_index++==1)packet[16]=28;
 memcpy(buf,packet,sizeof(packet));return sizeof(packet);
}
static int test_sendto(int fd,const void *buffer,size_t size,int f,const struct sockaddr *a,socklen_t n){
 assert(fd==5&&size==35);(void)f;(void)a;(void)n;const uint8_t *p=buffer;assert(p[6]==0&&p[7]==1&&p[size-4]==192&&p[size-1]==1);sent++;return (int)size;
}
static int xTaskCreate(void(*cb)(void*),const char *name,unsigned stack,void *arg,unsigned priority,TaskHandle_t *task){
 (void)name;assert(stack==TASK_STACK_DNS&&priority==TASK_PRIO_NET);if(task_error)return 0;*task=(void*)1;task_cb=cb;task_arg=arg;return 1;
}
static void vTaskDelete(void *p){assert(!p);}
static void vTaskDelay(unsigned ms){if(ms==DNS_RECV_RETRY_MS)retry_delays++;if(drain&&atomic_load(&s_dns_stop)&&atomic_load(&s_dns_running))task_cb(task_arg);}
#define socket test_socket
#define bind test_bind
#define setsockopt test_setsockopt
#define close test_close
#define recvfrom test_recvfrom
#define sendto test_sendto
'''
MAIN=r'''
int main(void){
 socket_error=1;assert(captive_portal_start_dns()==ESP_FAIL&&!closed);socket_error=0;
 bind_error=1;assert(captive_portal_start_dns()==ESP_FAIL&&closed==1);bind_error=0;
 timeout_error=1;assert(captive_portal_start_dns()==ESP_FAIL&&closed==2);timeout_error=0;
 task_error=1;assert(captive_portal_start_dns()==ESP_FAIL&&closed==3&&!s_dns_running);task_error=0;
 assert(captive_portal_start_dns()==ESP_OK&&s_dns_running);unsigned before=opened;
 assert(captive_portal_start_dns()==ESP_OK&&opened==before);
 task_cb(task_arg);assert(sent==1&&closed==4&&!s_dns_running&&s_dns_sock==-1&&retry_delays==1);
 assert(captive_portal_stop_dns());
 packet_index=0;assert(captive_portal_start_dns()==ESP_OK);drain=false;
 assert(!captive_portal_stop_dns());assert(s_dns_running&&closed==4);
 assert(captive_portal_start_dns()==ESP_ERR_INVALID_STATE);
 drain=true;assert(captive_portal_stop_dns()&&closed==5&&!s_dns_running);
 puts("PASS生产DNS：错误回收、仅A/IN回复、错误退避、socket任务所有权、有界停止与旧任务重启拒绝");
}
'''
def main():
 source=(ROOT/'main/captive_portal.c').read_text(encoding='utf8')
 body='\n'.join(prefix+' '+extract_function(source,name) for name,prefix in [('dns_task','static void'),('captive_portal_start_dns','esp_err_t'),('captive_portal_stop_dns','bool')])
 with tempfile.TemporaryDirectory(prefix='bp-dns-recovery-') as tmp:
  folder=Path(tmp);path=folder/'dns.c';path.write_text(PRE+body+MAIN,encoding='utf8');exe=folder/'dns'
  subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
   '-I',str(ROOT/'main'),'-I',str(ROOT/'components/bikepower_domain/include'),str(path),'-o',str(exe)],check=True)
  subprocess.run([str(exe)],check=True)
if __name__=='__main__':main()
