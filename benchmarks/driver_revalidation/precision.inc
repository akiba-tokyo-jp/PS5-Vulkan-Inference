/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "float_controls_spv.h"
static void run_qualification(VkPhysicalDevice physical,VkDevice device,VkQueue queue,VkQueue queue2,
        uint32_t family,uint32_t type,bool coherent,const VkPhysicalDeviceProperties *props,
        uint32_t timestamp_bits,VkPipeline compute,VkPipelineLayout layout,
        VkDescriptorSetLayout descriptor_layout,bool fp16) {
    (void)physical; (void)queue2; (void)compute; (void)fp16; (void)timestamp_bits;
    (void)run_common_qualification; (void)run_hardware;
    QBuffer buffer={0};
    VkDescriptorPool descriptors=VK_NULL_HANDLE;
    VkCommandPool pool=VK_NULL_HANDLE; VkCommandBuffer cb=VK_NULL_HANDLE;
    VkFence fence=VK_NULL_HANDLE; VkShaderModule shader=VK_NULL_HANDLE; VkPipeline pipeline=VK_NULL_HANDLE;
    FILE *output=NULL; unsigned variants=0; uint64_t scalars=0;
    char output_path[256]; snprintf(output_path,sizeof(output_path),"%s-%d-precision.u32",BENCH_LOG_PATH,getpid());
    int fd=open(output_path,O_WRONLY|O_CREAT|O_EXCL,0644);
    output=fd<0?NULL:fdopen(fd,"wb");
    if(!output) { if(fd>=0) close(fd); failures++; return; }
    if(!qbuffer(device,type,UINT64_C(4194304),&buffer)) goto done;
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1};
    VkDescriptorPoolCreateInfo di={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    QCALL(vkCreateDescriptorPool(device,&di,NULL,&descriptors));
    VkDescriptorSet set;
    VkDescriptorSetAllocateInfo dai={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=descriptors,.descriptorSetCount=1,.pSetLayouts=&descriptor_layout};
    QCALL(vkAllocateDescriptorSets(device,&dai,&set));
    VkDescriptorBufferInfo dbi={.buffer=buffer.buffer,.range=buffer.bytes};
    VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&dbi};
    vkUpdateDescriptorSets(device,1,&wr,0,NULL);
    VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT};
    QCALL(vkCreateCommandPool(device,&pi,NULL,&pool));
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    QCALL(vkAllocateCommandBuffers(device,&ca,&cb));
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO}; QCALL(vkCreateFence(device,&fi,NULL,&fence));
    report("FLOAT_MODES rte16=%u rte32=%u rtz16=%u rtz32=%u denorm_independence=%u rounding_independence=%u",revalidation_float.shaderRoundingModeRTEFloat16,revalidation_float.shaderRoundingModeRTEFloat32,revalidation_float.shaderRoundingModeRTZFloat16,revalidation_float.shaderRoundingModeRTZFloat32,revalidation_float.denormBehaviorIndependence,revalidation_float.roundingModeIndependence);
    for(unsigned mode=0;mode<8;mode++) {
        bool supported=reval_float_modes[mode].flush?revalidation_float.shaderDenormFlushToZeroFloat32:revalidation_float.shaderDenormPreserveFloat32;
        supported&=reval_float_modes[mode].rtz?revalidation_float.shaderRoundingModeRTZFloat32:revalidation_float.shaderRoundingModeRTEFloat32;
        supported&=revalidation_float.shaderSignedZeroInfNanPreserveFloat32;
        if(reval_float_modes[mode].half) {
            supported&=reval_float_modes[mode].flush?revalidation_float.shaderDenormFlushToZeroFloat16:revalidation_float.shaderDenormPreserveFloat16;
            supported&=reval_float_modes[mode].rtz?revalidation_float.shaderRoundingModeRTZFloat16:revalidation_float.shaderRoundingModeRTEFloat16;
            supported&=revalidation_float.shaderSignedZeroInfNanPreserveFloat16;
        }
        if(!supported) { report("PRECISION_SKIP mode=%u name=%s unsupported_property=1",mode,reval_float_modes[mode].name); continue; }
        variants++;
        VkShaderModuleCreateInfo sci={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=reval_float_modes[mode].bytes,.pCode=reval_float_modes[mode].code};
        QCALL(vkCreateShaderModule(device,&sci,NULL,&shader));
        for(unsigned w=0;w<2;w++) {
            unsigned wave_size=w?64:32;
            VkPipelineShaderStageRequiredSubgroupSizeCreateInfo wave={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_REQUIRED_SUBGROUP_SIZE_CREATE_INFO,.requiredSubgroupSize=wave_size};
            VkComputePipelineCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.flags=VK_PIPELINE_CREATE_CAPTURE_STATISTICS_BIT_KHR|VK_PIPELINE_CREATE_CAPTURE_INTERNAL_REPRESENTATIONS_BIT_KHR,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.pNext=&wave,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=shader,.pName="main"},.layout=layout};
            QCALL(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&pci,NULL,&pipeline));
            if(!hardware_capture(device,pipeline,mode*2+w+1)) { failures++; goto done; }
            for(unsigned test=0;test<9;test++) {
                const unsigned n=65536;
                hw_numeric_inputs(&buffer,n,test%8);
                if(test==8) {
                    uint32_t random=UINT32_C(0x9e3779b9);
                    for(unsigned i=0;i<n;i++) {
                        random^=random<<13; random^=random>>17; random^=random<<5; buffer.map[i]=random;
                        random^=random<<13; random^=random>>17; random^=random<<5; buffer.map[n+i]=random;
                        buffer.map[2*n+i]=(i&1?UINT32_C(0x80000000):0)|((111+i%33)<<23)|(random&UINT32_C(0x7fffff));
                    }
                }
                QCALL(qsync(device,&buffer,coherent,false));
                QCALL(vkResetCommandPool(device,pool,0)); QCALL(vkResetFences(device,1,&fence));
                VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO}; QCALL(vkBeginCommandBuffer(cb,&bi));
                qbarrier(cb,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT);
                uint32_t parameters[2]={n,test};
                vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline); vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
                vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,8,parameters); vkCmdDispatch(cb,n/64,1,1);
                qbarrier(cb,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT);
                QCALL(vkEndCommandBuffer(cb));
                VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb}; gpu_work_may_be_pending=true;
                QCALL(vkQueueSubmit(queue,1,&si,fence)); QCALL(vkWaitForFences(device,1,&fence,VK_TRUE,UINT64_C(10000000000))); gpu_work_may_be_pending=false;
                QCALL(qsync(device,&buffer,coherent,true));
                if(test<8 && !reval_float_modes[mode].flush && !reval_float_modes[mode].rtz && !hw_numeric_check(&buffer,n,test,wave_size)) { failures++; goto done; }
                if(fwrite(buffer.map+3*n,4,n,output)!=n || fflush(output) || fsync(fileno(output))) { report("FAIL precision vector write errno=%d",errno); failures++; goto done; }
                scalars+=n;
                report("PRECISION mode=%u name=%s wave=%u test=%u scalars=%u cumulative_scalars=%llu strict_CPU_reference=%u",mode,reval_float_modes[mode].name,wave_size,test,n,(unsigned long long)scalars,test<8 && !reval_float_modes[mode].flush && !reval_float_modes[mode].rtz);
            }
            vkDestroyPipeline(device,pipeline,NULL); pipeline=VK_NULL_HANDLE;
        }
        vkDestroyShaderModule(device,shader,NULL); shader=VK_NULL_HANDLE;
    }
    report("PRECISION_COMPLETE variants=%u wave_variants=%u scalars=%llu bytes=%llu unsupported_cases_reported=1 all_float_modes_proven=0",variants,variants*2,(unsigned long long)scalars,(unsigned long long)(scalars*4));
done:
    if(gpu_work_may_be_pending) { report("PRECISION cleanup=retained completion_uncertain=1"); return; }
    if(pipeline) vkDestroyPipeline(device,pipeline,NULL);
    if(shader) vkDestroyShaderModule(device,shader,NULL);
    if(fence) vkDestroyFence(device,fence,NULL);
    if(pool) vkDestroyCommandPool(device,pool,NULL);
    if(descriptors) vkDestroyDescriptorPool(device,descriptors,NULL);
    qfree(device,&buffer);
    if(output && fclose(output)) failures++;
    (void)props;
}
