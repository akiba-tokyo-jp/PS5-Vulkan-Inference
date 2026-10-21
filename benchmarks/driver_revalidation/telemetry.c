/* SPDX-License-Identifier: MIT
 * Read-only optional diagnostics. Public ABI references:
 * https://github.com/drakmor/ps5-hwinfo/blob/main/main.c
 * No identity, fan, clock, firmware or GPU state is changed.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/param.h>
#include <sys/sysctl.h>
#include <sys/user.h>
#include <time.h>
#include <unistd.h>
int sceKernelGetCpuTemperature(int *);
int sceKernelGetSocSensorTemperature(int,int *);
long sceKernelGetCpuFrequency(void);
int sceKernelGetSocClock(uint32_t *);
int main(int argc,char **argv) {
    const char prefix[]="/data/ai/moss-driver-telemetry-";
    if(argc!=3 || strncmp(argv[1],prefix,sizeof(prefix)-1) || strstr(argv[1],"..")) return 2;
    FILE *out=fopen(argv[1],"wx"); if(!out) return 3;
    int cpu=-1,soc0=-1,soc1=-1;
    int cpu_rc=sceKernelGetCpuTemperature(&cpu);
    int soc0_rc=sceKernelGetSocSensorTemperature(0,&soc0);
    int soc1_rc=sceKernelGetSocSensorTemperature(1,&soc1);
    struct { uint64_t before[2]; uint32_t values[64]; uint64_t after[2]; } clock;
    memset(&clock,0,sizeof(clock));
    clock.before[0]=clock.before[1]=clock.after[0]=clock.after[1]=UINT64_C(0x1b1ab56471774169);
    int clock_rc=sceKernelGetSocClock(clock.values);
    int intact=clock.before[0]==UINT64_C(0x1b1ab56471774169) && clock.before[1]==clock.before[0] && clock.after[0]==clock.before[0] && clock.after[1]==clock.before[0];
    fprintf(out,"TELEMETRY unix_time=%lld cpu_rc=%d cpu_celsius=%d soc0_rc=%d soc0_celsius=%d soc1_rc=%d soc1_celsius=%d cpu_frequency_raw=%ld clock_rc=%d clock_canaries=%d clock20_raw=%u clock23_raw=%u clock24_raw=%u clock_labels_independently_verified=0\n",(long long)time(NULL),cpu_rc,cpu,soc0_rc,soc0,soc1_rc,soc1,sceKernelGetCpuFrequency(),clock_rc,intact,clock.values[20],clock.values[23],clock.values[24]);
    int pid=atoi(argv[2]);
    if(pid>0) {
        struct { uint64_t before[2]; union { uint64_t align; unsigned char bytes[4096]; } raw; uint64_t after[2]; } info;
        memset(&info,0,sizeof(info));
        info.before[0]=info.before[1]=info.after[0]=info.after[1]=UINT64_C(0x1b1ab56471774169);
        int mib[4]={CTL_KERN,KERN_PROC,KERN_PROC_PID,pid}; size_t bytes=sizeof(info.raw.bytes);
        int rc=sysctl(mib,4,info.raw.bytes,&bytes,NULL,0);
        int safe=info.before[0]==UINT64_C(0x1b1ab56471774169) && info.before[1]==info.before[0] && info.after[0]==info.before[0] && info.after[1]==info.before[0];
        struct kinfo_proc value; memset(&value,0,sizeof(value));
        if(!rc && safe && bytes>=sizeof(value)) memcpy(&value,info.raw.bytes,sizeof(value));
        int valid=!rc && safe && value.ki_structsize==sizeof(value) && value.ki_pid==pid && value.ki_rssize>=0;
        fprintf(out,"RESIDENT target_pid=%d rc=%d bytes=%llu header_size=%llu observed_size=%d pid=%d start_sec=%lld start_usec=%lld rss_pages=%lld page_bytes=%d virtual_bytes=%llu canaries=%d layout_valid=%d\n",pid,rc,(unsigned long long)bytes,(unsigned long long)sizeof(value),value.ki_structsize,value.ki_pid,(long long)value.ki_start.tv_sec,(long long)value.ki_start.tv_usec,(long long)value.ki_rssize,getpagesize(),(unsigned long long)value.ki_size,safe,valid);
        intact= safe && intact;
    }
    fprintf(out,"END readonly=1 GPU_calls=0 state_changes=0\n");
    int failed=fflush(out) || fsync(fileno(out)); failed=fclose(out) || failed;
    return failed || !intact;
}
