/* SPDX-License-Identifier: GPL-3.0-or-later */
#include <math.h>
#include "mixed_spv.h"
#include "quant_spv.h"
#include "numeric_spv.h"

/* Retain the original full readbacks, copy tests and concurrent stress. */
#define run_qualification run_common_qualification
#include "../vulkan_qualification/qualification.inc"
#undef run_qualification
#define QCALL(call) do { if (!qcheck((call), #call)) goto done; } while (0)
#include "numeric.inc"
#ifndef BENCH_HARDWARE_BATCH
#define BENCH_HARDWARE_BATCH 16
#endif
_Static_assert(BENCH_HARDWARE_BATCH>=16 && BENCH_HARDWARE_BATCH<=256,"Bounded hardware dispatch batch");

static VkPhysicalDevicePipelineExecutablePropertiesFeaturesKHR hw_executable;
static VkPhysicalDeviceSubgroupSizeControlFeatures hw_subgroup;
static uint32_t hw_min_wave, hw_max_wave;
static bool hw_required_wave;

static bool hardware_device_setup(VkInstance instance, VkPhysicalDevice physical,
        VkDeviceCreateInfo *create, VkPhysicalDeviceShaderFloat16Int8Features *narrow) {
    uint32_t count=0;
    if (!qcheck(vkEnumerateDeviceExtensionProperties(physical,NULL,&count,NULL),"hardware extensions count") || count>2048) return false;
    VkExtensionProperties *extensions=calloc(count?count:1,sizeof(*extensions));
    if (!extensions) return false;
    VkResult r=vkEnumerateDeviceExtensionProperties(physical,NULL,&count,extensions);
    bool executable=false, subgroup=false, dot=false;
    for (uint32_t i=0;r==VK_SUCCESS && i<count;i++) {
        executable |= !strcmp(extensions[i].extensionName,VK_KHR_PIPELINE_EXECUTABLE_PROPERTIES_EXTENSION_NAME);
        subgroup |= !strcmp(extensions[i].extensionName,VK_EXT_SUBGROUP_SIZE_CONTROL_EXTENSION_NAME);
        dot |= !strcmp(extensions[i].extensionName,VK_KHR_SHADER_INTEGER_DOT_PRODUCT_EXTENSION_NAME);
    }
    free(extensions);
    if (!qcheck(r,"hardware extensions") || !executable || !subgroup) {
        report("FAIL hardware required_extensions executable=%u subgroup=%u",executable,subgroup); return false;
    }
    hw_subgroup=(VkPhysicalDeviceSubgroupSizeControlFeatures){.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SUBGROUP_SIZE_CONTROL_FEATURES};
    hw_executable=(VkPhysicalDevicePipelineExecutablePropertiesFeaturesKHR){
        .sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PIPELINE_EXECUTABLE_PROPERTIES_FEATURES_KHR,.pNext=&hw_subgroup};
    VkPhysicalDeviceFeatures2 features={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,.pNext=&hw_executable};
    vkGetPhysicalDeviceFeatures2(physical,&features);
    if (!hw_executable.pipelineExecutableInfo || !hw_subgroup.subgroupSizeControl) return false;
    PFN_vkGetPhysicalDeviceProperties2 get_properties=(PFN_vkGetPhysicalDeviceProperties2)
        vk_icdGetInstanceProcAddr(instance,"vkGetPhysicalDeviceProperties2");
    if (!get_properties) return false;
    VkPhysicalDeviceFloatControlsProperties floats={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FLOAT_CONTROLS_PROPERTIES};
    VkPhysicalDeviceShaderIntegerDotProductProperties dots={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_INTEGER_DOT_PRODUCT_PROPERTIES,.pNext=&floats};
    VkPhysicalDeviceSubgroupSizeControlProperties sizes={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SUBGROUP_SIZE_CONTROL_PROPERTIES,
        .pNext=dot?(void*)&dots:(void*)&floats};
    VkPhysicalDeviceProperties2 properties={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,.pNext=&sizes};
    get_properties(physical,&properties);
    hw_min_wave=sizes.minSubgroupSize; hw_max_wave=sizes.maxSubgroupSize;
    hw_required_wave=(sizes.requiredSubgroupSizeStages&VK_SHADER_STAGE_COMPUTE_BIT)!=0;
    report("HARDWARE subgroup_min=%u subgroup_max=%u required_compute=%u LDS_limit=%u dot8_signed_accelerated=%u dot8_unsigned_accelerated=%u",
        hw_min_wave,hw_max_wave,hw_required_wave,properties.properties.limits.maxComputeSharedMemorySize,
        dots.integerDotProduct4x8BitPackedSignedAccelerated,dots.integerDotProduct4x8BitPackedUnsignedAccelerated);
    report("HFLOAT denorm_preserve16=%u denorm_preserve32=%u denorm_flush16=%u denorm_flush32=%u signed_zero_inf_nan16=%u signed_zero_inf_nan32=%u default_execution_modes=1",
        floats.shaderDenormPreserveFloat16,floats.shaderDenormPreserveFloat32,
        floats.shaderDenormFlushToZeroFloat16,floats.shaderDenormFlushToZeroFloat32,
        floats.shaderSignedZeroInfNanPreserveFloat16,floats.shaderSignedZeroInfNanPreserveFloat32);
    if (!hw_required_wave || hw_min_wave>32 || hw_max_wave<64) return false;
    static const char *names[]={VK_KHR_PIPELINE_EXECUTABLE_PROPERTIES_EXTENSION_NAME,VK_EXT_SUBGROUP_SIZE_CONTROL_EXTENSION_NAME};
    create->enabledExtensionCount=2; create->ppEnabledExtensionNames=names;
    narrow->pNext=&hw_executable;
    return true;
}

static bool hardware_capture(VkDevice device,VkPipeline pipeline,unsigned id) {
    PFN_vkGetPipelineExecutablePropertiesKHR properties=(PFN_vkGetPipelineExecutablePropertiesKHR)vkGetDeviceProcAddr(device,"vkGetPipelineExecutablePropertiesKHR");
    PFN_vkGetPipelineExecutableStatisticsKHR statistics=(PFN_vkGetPipelineExecutableStatisticsKHR)vkGetDeviceProcAddr(device,"vkGetPipelineExecutableStatisticsKHR");
    PFN_vkGetPipelineExecutableInternalRepresentationsKHR representations=(PFN_vkGetPipelineExecutableInternalRepresentationsKHR)vkGetDeviceProcAddr(device,"vkGetPipelineExecutableInternalRepresentationsKHR");
    if (!properties || !statistics || !representations) return false;
    VkPipelineInfoKHR pi={.sType=VK_STRUCTURE_TYPE_PIPELINE_INFO_KHR,.pipeline=pipeline};
    uint32_t count=0;
    if (!qcheck(properties(device,&pi,&count,NULL),"hardware executable count") || count!=1) return false;
    VkPipelineExecutablePropertiesKHR ep={.sType=VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_PROPERTIES_KHR};
    if (!qcheck(properties(device,&pi,&count,&ep),"hardware executable")) return false;
    report("HEXEC id=%u actual_wave=%u stages=%u",id,ep.subgroupSize,ep.stages);
    VkPipelineExecutableInfoKHR ei={.sType=VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_INFO_KHR,.pipeline=pipeline,.executableIndex=0};
    count=0;
    if (!qcheck(statistics(device,&ei,&count,NULL),"hardware statistics count") || count>128) return false;
    VkPipelineExecutableStatisticKHR *stats=calloc(count?count:1,sizeof(*stats));
    if (!stats) return false;
    for (uint32_t i=0;i<count;i++) stats[i].sType=VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_STATISTIC_KHR;
    bool ok=qcheck(statistics(device,&ei,&count,stats),"hardware statistics");
    for(uint32_t i=0;ok && i<count;i++) if(stats[i].format==VK_PIPELINE_EXECUTABLE_STATISTIC_FORMAT_UINT64_KHR)
        report("HSTAT id=%u name=\"%s\" value=%llu",id,stats[i].name,(unsigned long long)stats[i].value.u64);
    free(stats);
    count=0;
    if (!ok || !qcheck(representations(device,&ei,&count,NULL),"hardware representation count") || count>8) return false;
    VkPipelineExecutableInternalRepresentationKHR *reps=calloc(count?count:1,sizeof(*reps));
    if (!reps) return false;
    for(uint32_t i=0;i<count;i++) reps[i].sType=VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_INTERNAL_REPRESENTATION_KHR;
    ok=qcheck(representations(device,&ei,&count,reps),"hardware representation sizes");
    bool binary=false;
    uint32_t allocated=count;
    for(uint32_t i=0;ok && i<count;i++) {
        if(reps[i].dataSize>4*1024*1024) { ok=false; break; }
        reps[i].pData=calloc(reps[i].dataSize?reps[i].dataSize:1,1);
        if(!reps[i].pData) ok=false;
    }
    if(ok) ok=qcheck(representations(device,&ei,&count,reps),"hardware representations");
    for(uint32_t i=0;ok && i<count;i++) {
        report("HREP id=%u name=\"%s\" bytes=%llu text=%u",id,reps[i].name,(unsigned long long)reps[i].dataSize,reps[i].isText);
        if(!reps[i].isText && !strcmp(reps[i].name,"AMD machine code")) {
            if(!reps[i].dataSize || reps[i].dataSize%4) { ok=false; break; }
            binary=true;
            const uint32_t *words=reps[i].pData;
            for(size_t at=0;at<reps[i].dataSize/4;at+=16) {
                char text[16*9+1]={0}; size_t used=0;
                for(size_t j=at;j<at+16 && j<reps[i].dataSize/4;j++)
                    used+=(size_t)snprintf(text+used,sizeof(text)-used,"%08x ",words[j]);
                report("HISA id=%u word=%llu data=%s",id,(unsigned long long)at,text);
            }
        }
    }
    for(uint32_t i=0;i<allocated;i++) free(reps[i].pData);
    free(reps);
    return ok && binary && log_healthy;
}

static void run_hardware(VkPhysicalDevice physical,VkDevice device,VkQueue queue,
        uint32_t family,uint32_t type,bool coherent,const VkPhysicalDeviceProperties *props,
        uint32_t timestamp_bits,VkPipelineLayout layout,VkDescriptorSetLayout descriptor_layout) {
    (void)physical;
    QBuffer buffer={0}; VkDescriptorPool descriptors=VK_NULL_HANDLE;
    VkCommandPool pool=VK_NULL_HANDLE; VkCommandBuffer cb=VK_NULL_HANDLE;
    VkFence fence=VK_NULL_HANDLE; VkQueryPool queries=VK_NULL_HANDLE;
    VkShaderModule shader=VK_NULL_HANDLE; VkPipeline captured=VK_NULL_HANDLE, pipeline=VK_NULL_HANDLE;
    if (!timestamp_bits || props->limits.timestampPeriod<=0 || !qbuffer(device,type,4*1024*1024,&buffer)) { failures++; goto done; }
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1};
    VkDescriptorPoolCreateInfo dci={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    QCALL(vkCreateDescriptorPool(device,&dci,NULL,&descriptors));
    VkDescriptorSet set;
    VkDescriptorSetAllocateInfo dai={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=descriptors,.descriptorSetCount=1,.pSetLayouts=&descriptor_layout};
    QCALL(vkAllocateDescriptorSets(device,&dai,&set));
    VkDescriptorBufferInfo dbi={.buffer=buffer.buffer,.range=buffer.bytes};
    VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&dbi};
    vkUpdateDescriptorSets(device,1,&wr,0,NULL);
    VkCommandPoolCreateInfo cpi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    QCALL(vkCreateCommandPool(device,&cpi,NULL,&pool));
    VkCommandBufferAllocateInfo cai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    QCALL(vkAllocateCommandBuffers(device,&cai,&cb));
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    QCALL(vkCreateFence(device,&fi,NULL,&fence));
    VkQueryPoolCreateInfo qi={.sType=VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,.queryType=VK_QUERY_TYPE_TIMESTAMP,.queryCount=2};
    QCALL(vkCreateQueryPool(device,&qi,NULL,&queries));
    unsigned id=0;
    const uint32_t sizes[]={31,33,128,256}, locals[]={64,128,256}, waves[]={32,64};
    for(unsigned mode=0;mode<2;mode++) for(unsigned l=0;l<3;l++) for(unsigned w=0;w<2;w++) {
        const uint32_t *code=mode?quant_spv:mixed_spv;
        size_t code_bytes=mode?sizeof(quant_spv):sizeof(mixed_spv);
        VkShaderModuleCreateInfo sci={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=code_bytes,.pCode=code};
        QCALL(vkCreateShaderModule(device,&sci,NULL,&shader));
        uint32_t local=locals[l];
        VkSpecializationMapEntry entry={.constantID=0,.offset=0,.size=4};
        VkSpecializationInfo spec={.mapEntryCount=1,.pMapEntries=&entry,.dataSize=4,.pData=&local};
        VkPipelineShaderStageRequiredSubgroupSizeCreateInfo wave={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_REQUIRED_SUBGROUP_SIZE_CREATE_INFO,.requiredSubgroupSize=waves[w]};
        VkComputePipelineCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,
            .flags=VK_PIPELINE_CREATE_CAPTURE_STATISTICS_BIT_KHR|VK_PIPELINE_CREATE_CAPTURE_INTERNAL_REPRESENTATIONS_BIT_KHR,
            .stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.pNext=&wave,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=shader,.pName="main",.pSpecializationInfo=&spec},.layout=layout};
        id++;
        QCALL(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&pci,NULL,&captured));
        report("HCASE id=%u mode=%s local=%u requested_wave=%u",id,mode?"synthetic_nibble_f32acc":"f16_input_f32acc",local,waves[w]);
        if(!hardware_capture(device,captured,id)) { failures++; goto done; }
        vkDestroyPipeline(device,captured,NULL); captured=VK_NULL_HANDLE;
        pci.flags=0;
        QCALL(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&pci,NULL,&pipeline));
        for(unsigned s=0;s<4;s++) {
            if(s<2 && l!=0) continue;
            uint32_t n=sizes[s], batch=s<2?1:BENCH_HARDWARE_BATCH, rounds=s<2?1:7;
            memset(buffer.map,0,(size_t)buffer.bytes);
            for(uint32_t i=0;i<n*n;i++) {
                int av=(int)((i/n+i%n)%7)-3, bv=(int)((i/n*3+i%n)%7)-3;
                if(mode) buffer.map[i/8]|=(uint32_t)(av+8)<<(4*(i%8));
                else buffer.map[i/2]|=(uint32_t)qhalf(av)<<(16*(i%2));
                buffer.map[n*n+i/2]|=(uint32_t)qhalf(bv)<<(16*(i%2));
            }
            QCALL(qsync(device,&buffer,coherent,false));
            for(unsigned round=0;round<rounds;round++) {
                QCALL(vkResetCommandPool(device,pool,0)); QCALL(vkResetFences(device,1,&fence));
                VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
                QCALL(vkBeginCommandBuffer(cb,&bi));
                qbarrier(cb,VK_PIPELINE_STAGE_HOST_BIT|VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_ACCESS_HOST_WRITE_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT);
                vkCmdResetQueryPool(cb,queries,0,2); vkCmdWriteTimestamp(cb,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,queries,0);
                uint32_t params[2]={n,0};
                vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
                vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
                vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,8,params);
                for(uint32_t repeat=0;repeat<batch;repeat++) {
                    if(repeat) qbarrier(cb,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_WRITE_BIT);
                    vkCmdDispatch(cb,(n*n+local-1)/local,1,1);
                }
                qbarrier(cb,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT);
                vkCmdWriteTimestamp(cb,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,queries,1);
                QCALL(vkEndCommandBuffer(cb));
                VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
                uint64_t start=clock_ns(CLOCK_MONOTONIC); gpu_work_may_be_pending=true;
                QCALL(vkQueueSubmit(queue,1,&si,fence));
                QCALL(vkWaitForFences(device,1,&fence,VK_TRUE,UINT64_C(10000000000)));
                gpu_work_may_be_pending=false;
                uint64_t wall=clock_ns(CLOCK_MONOTONIC)-start;
                uint64_t ticks[2]={0},mask=timestamp_bits>=64?UINT64_MAX:((UINT64_C(1)<<timestamp_bits)-1);
                QCALL(vkGetQueryPoolResults(device,queries,0,2,sizeof(ticks),ticks,8,VK_QUERY_RESULT_64_BIT));
                uint64_t ns=(uint64_t)(((ticks[1]-ticks[0])&mask)*(double)props->limits.timestampPeriod);
                QCALL(qsync(device,&buffer,coherent,true));
                uint32_t mismatches=0;
                for(uint32_t row=0;row<n;row++) for(uint32_t col=0;col<n;col++) {
                    int expected=0;
                    for(uint32_t k=0;k<n;k++) expected+=((int)((row+k)%7)-3)*((int)((k*3+col)%7)-3);
                    float actual; memcpy(&actual,&buffer.map[2*n*n+row*n+col],4);
                    mismatches+=!__builtin_isfinite(actual) || actual!=expected/64.0f;
                }
                report("HMEASURE id=%u n=%u batch=%u round=%u phase=%s GPU_ns=%llu wall_ns=%llu mismatches=%u",id,n,batch,round,s<2?"edge":round<2?"warmup":"warm",(unsigned long long)ns,(unsigned long long)wall,mismatches);
                if(mismatches || !ns || ns>wall+100000) { failures++; goto done; }
            }
        }
        vkDestroyPipeline(device,pipeline,NULL); pipeline=VK_NULL_HANDLE;
        vkDestroyShaderModule(device,shader,NULL); shader=VK_NULL_HANDLE;
    }
    /* Exhaust the half encodings under the unchanged shader's default modes.
     * This diagnostic gate is stricter than unspecified-mode portability.
     * Preserve a baseline failure rather than relaxing its reference afterward. */
    for(unsigned w=0;w<2;w++) {
        VkShaderModuleCreateInfo sci={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(numeric_spv),.pCode=numeric_spv};
        QCALL(vkCreateShaderModule(device,&sci,NULL,&shader));
        VkPipelineShaderStageRequiredSubgroupSizeCreateInfo wave={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_REQUIRED_SUBGROUP_SIZE_CREATE_INFO,.requiredSubgroupSize=waves[w]};
        VkComputePipelineCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,
            .flags=VK_PIPELINE_CREATE_CAPTURE_STATISTICS_BIT_KHR|VK_PIPELINE_CREATE_CAPTURE_INTERNAL_REPRESENTATIONS_BIT_KHR,
            .stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.pNext=&wave,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=shader,.pName="main"},.layout=layout};
        id++;
        QCALL(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&pci,NULL,&captured));
        report("HCASE id=%u mode=half_encoding_numeric local=64 requested_wave=%u",id,waves[w]);
        if(!hardware_capture(device,captured,id)) { failures++; goto done; }
        vkDestroyPipeline(device,captured,NULL); captured=VK_NULL_HANDLE;
        pci.flags=0;
        QCALL(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&pci,NULL,&pipeline));
        for(unsigned test=0;test<8;test++) {
            const uint32_t n=65536;
            hw_numeric_inputs(&buffer,n,test);
            QCALL(qsync(device,&buffer,coherent,false));
            QCALL(vkResetCommandPool(device,pool,0)); QCALL(vkResetFences(device,1,&fence));
            VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
            QCALL(vkBeginCommandBuffer(cb,&bi));
            qbarrier(cb,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT);
            uint32_t params[2]={n,test};
            vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
            vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
            vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,8,params);
            vkCmdDispatch(cb,n/64,1,1);
            qbarrier(cb,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT);
            QCALL(vkEndCommandBuffer(cb));
            VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
            gpu_work_may_be_pending=true;
            QCALL(vkQueueSubmit(queue,1,&si,fence));
            QCALL(vkWaitForFences(device,1,&fence,VK_TRUE,UINT64_C(10000000000)));
            gpu_work_may_be_pending=false;
            QCALL(qsync(device,&buffer,coherent,true));
            if(!hw_numeric_check(&buffer,n,test,waves[w])) { failures++; goto done; }
        }
        vkDestroyPipeline(device,pipeline,NULL); pipeline=VK_NULL_HANDLE;
        vkDestroyShaderModule(device,shader,NULL); shader=VK_NULL_HANDLE;
    }
done:
    if(gpu_work_may_be_pending) { report("HARDWARE cleanup=retained completion_uncertain=1"); return; }
    if(captured) vkDestroyPipeline(device,captured,NULL);
    if(pipeline) vkDestroyPipeline(device,pipeline,NULL);
    if(shader) vkDestroyShaderModule(device,shader,NULL);
    if(queries) vkDestroyQueryPool(device,queries,NULL);
    if(fence) vkDestroyFence(device,fence,NULL);
    if(pool) vkDestroyCommandPool(device,pool,NULL);
    if(descriptors) vkDestroyDescriptorPool(device,descriptors,NULL);
    qfree(device,&buffer);
}

static void run_qualification(VkPhysicalDevice physical,VkDevice device,VkQueue queue,VkQueue queue2,
        uint32_t family,uint32_t type,bool coherent,const VkPhysicalDeviceProperties *props,
        uint32_t timestamp_bits,VkPipeline compute,VkPipelineLayout layout,
        VkDescriptorSetLayout descriptor_layout,bool fp16) {
    run_hardware(physical,device,queue,family,type,coherent,props,timestamp_bits,layout,descriptor_layout);
    if(!failures && !gpu_work_may_be_pending)
        run_common_qualification(physical,device,queue,queue2,family,type,coherent,props,timestamp_bits,compute,layout,descriptor_layout,fp16);
}
