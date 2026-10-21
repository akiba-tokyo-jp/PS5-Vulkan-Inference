/* SPDX-License-Identifier: GPL-3.0-or-later */
static VkPipelineCache revalidation_pipeline_cache;
static unsigned revalidation_cache_calls,revalidation_cache_hits,revalidation_cache_valid;
static VkResult revalidation_create_pipelines(VkDevice device,VkPipelineCache cache,uint32_t count,
        const VkComputePipelineCreateInfo *infos,const VkAllocationCallbacks *allocator,VkPipeline *pipelines) {
    if(count!=1) return VK_ERROR_INITIALIZATION_FAILED;
    VkPipelineCreationFeedback pipeline_feedback={0},stage_feedback={0};
    VkPipelineCreationFeedbackCreateInfo feedback={.sType=VK_STRUCTURE_TYPE_PIPELINE_CREATION_FEEDBACK_CREATE_INFO,
        .pNext=infos->pNext,.pPipelineCreationFeedback=&pipeline_feedback,
        .pipelineStageCreationFeedbackCount=1,.pPipelineStageCreationFeedbacks=&stage_feedback};
    VkComputePipelineCreateInfo copy=*infos; copy.pNext=&feedback;
    VkResult result=vkCreateComputePipelines(device,cache,1,&copy,allocator,pipelines);
    revalidation_cache_calls++;
    bool valid=(pipeline_feedback.flags&VK_PIPELINE_CREATION_FEEDBACK_VALID_BIT)!=0;
    bool hit=(pipeline_feedback.flags&VK_PIPELINE_CREATION_FEEDBACK_APPLICATION_PIPELINE_CACHE_HIT_BIT)!=0;
    revalidation_cache_valid+=valid; revalidation_cache_hits+=hit;
    report("CACHE_PIPELINE index=%u result=%d feedback_valid=%u application_cache_hit=%u creation_ns=%llu stage_flags=%u",revalidation_cache_calls,result,valid,hit,(unsigned long long)pipeline_feedback.duration,stage_feedback.flags);
    return result;
}
