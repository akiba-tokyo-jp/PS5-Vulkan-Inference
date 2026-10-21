/* SPDX-License-Identifier: MIT
 * Read-only optional diagnostics. Public ABI references:
 * https://github.com/drakmor/ps5-hwinfo/blob/main/main.c
 * No identity, fan, clock, firmware or GPU state is changed.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
int sceKernelGetCpuTemperature(int *);
int sceKernelGetSocSensorTemperature(int,int *);
long sceKernelGetCpuFrequency(void);
int sceKernelGetSocClock(uint32_t *);
int main(int argc,char **argv) {
    const char prefix[]="/data/ai/moss-driver-telemetry-";
    if(argc!=2 || strncmp(argv[1],prefix,sizeof(prefix)-1) || strstr(argv[1],"..")) return 2;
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
    fprintf(out,"END readonly=1 GPU_calls=0 state_changes=0\n");
    int failed=fflush(out) || fsync(fileno(out)); failed=fclose(out) || failed;
    return failed || !intact;
}
