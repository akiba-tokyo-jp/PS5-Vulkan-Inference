/* SPDX-License-Identifier: GPL-3.0-or-later
 * Repeated real compiler/pipeline/allocation/arithmetic work after proven fences.
 */
void radv_ps5_winsys_heap_usage(uint64_t *,uint64_t *,uint64_t *);
static void run_qualification(VkPhysicalDevice physical,VkDevice device,VkQueue queue,VkQueue queue2,
        uint32_t family,uint32_t type,bool coherent,const VkPhysicalDeviceProperties *props,
        uint32_t timestamp_bits,VkPipeline compute,VkPipelineLayout layout,
        VkDescriptorSetLayout descriptor_layout,bool fp16) {
    (void)queue2; (void)compute; (void)fp16;
    (void)run_common_qualification;
    unsigned seconds=qduration();
    if (!seconds) { report("FAIL invalid lifetime duration"); failures++; return; }
    VkPhysicalDeviceMemoryProperties memory;
    vkGetPhysicalDeviceMemoryProperties(physical,&memory);
    uint64_t start=clock_ns(CLOCK_MONOTONIC);
    unsigned cycle=0;
    uint64_t warm_driver_bytes=UINT64_MAX;
    report("LIFETIME_BEGIN seconds=%u cache_disabled=1 model_used=0 temperature_sensor_available=0",seconds);
    do {
        revalidation_quiet=cycle>=2;
        report("LIFETIME_CYCLE_BEGIN index=%u elapsed_ns=%llu",cycle,(unsigned long long)(clock_ns(CLOCK_MONOTONIC)-start));
        run_hardware(physical,device,queue,family,type,coherent,props,timestamp_bits,layout,descriptor_layout);
        if(failures || gpu_work_may_be_pending) break;
        inventory_memory(physical,&memory);
        uint64_t pool_bytes=0,available_bytes=0,driver_bytes=0;
        radv_ps5_winsys_heap_usage(&pool_bytes,&available_bytes,&driver_bytes);
        size_t direct_total=sceKernelGetDirectMemorySize(),direct_available=0;
        off_t direct_start=0;
        int direct_rc=sceKernelAvailableDirectMemorySize(0,(off_t)direct_total,0x4000,&direct_start,&direct_available);
        report("LIFETIME_MEMORY cycle=%u pool_bytes=%llu available_bytes=%llu driver_bytes=%llu direct_query_rc=%d largest_free_direct_extent=%llu",cycle,(unsigned long long)pool_bytes,(unsigned long long)available_bytes,(unsigned long long)driver_bytes,direct_rc,(unsigned long long)direct_available);
        if(cycle==1) warm_driver_bytes=driver_bytes;
        if(cycle>1 && driver_bytes>warm_driver_bytes+UINT64_C(67108864)) {
            report("FAIL driver_allocation_plateau cycle=%u growth_limit_bytes=67108864",cycle); failures++; break;
        }
        report("LIFETIME_CYCLE_END index=%u elapsed_ns=%llu retained_objects=0",cycle,(unsigned long long)(clock_ns(CLOCK_MONOTONIC)-start));
        cycle++;
    } while(clock_ns(CLOCK_MONOTONIC)-start<(uint64_t)seconds*UINT64_C(1000000000) && cycle<4096);
    revalidation_quiet=false;
    report("LIFETIME_END cycles=%u elapsed_ns=%llu errors=%d pending=%u",cycle,(unsigned long long)(clock_ns(CLOCK_MONOTONIC)-start),failures,gpu_work_may_be_pending);
    if(!failures && !gpu_work_may_be_pending && clock_ns(CLOCK_MONOTONIC)-start<(uint64_t)seconds*UINT64_C(1000000000)) {
        report("FAIL lifetime cycle ceiling reached before requested duration"); failures++;
    }
}
