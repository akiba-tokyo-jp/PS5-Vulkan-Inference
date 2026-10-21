/* SPDX-License-Identifier: GPL-3.0-or-later
 * Bounded, valid Vulkan work only. A failed submit/wait retains every object
 * until the host closes the native title through the normal OS service.
 */
#include "gemm32_spv.h"
#include "gemm16_spv.h"
#include "gemm8_spv.h"

typedef struct {
    VkBuffer buffer;
    VkDeviceMemory memory;
    uint32_t *map;
    VkDeviceSize bytes;
} QBuffer;

static bool qcheck(VkResult r, const char *what) {
    if (r == VK_SUCCESS) return true;
    report("FAIL qualification operation=%s result=%d", what, r);
    failures++;
    return false;
}
#define QCALL(call) do { if (!qcheck((call), #call)) goto done; } while (0)

static bool qbuffer(VkDevice device, uint32_t type, VkDeviceSize bytes, QBuffer *b) {
    b->bytes=bytes;
    VkBufferCreateInfo ci={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=bytes,
        .usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT};
    if (!qcheck(vkCreateBuffer(device,&ci,NULL,&b->buffer),"qbuffer create")) return false;
    VkMemoryRequirements req; vkGetBufferMemoryRequirements(device,b->buffer,&req);
    if (!(req.memoryTypeBits&(1u<<type))) { report("FAIL qbuffer incompatible memory type"); failures++; return false; }
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=req.size,.memoryTypeIndex=type};
    return qcheck(vkAllocateMemory(device,&ai,NULL,&b->memory),"qbuffer allocate") &&
        qcheck(vkBindBufferMemory(device,b->buffer,b->memory,0),"qbuffer bind") &&
        qcheck(vkMapMemory(device,b->memory,0,VK_WHOLE_SIZE,0,(void**)&b->map),"qbuffer map");
}

static void qfree(VkDevice device,QBuffer *b) {
    if (b->map) vkUnmapMemory(device,b->memory);
    if (b->buffer) vkDestroyBuffer(device,b->buffer,NULL);
    if (b->memory) vkFreeMemory(device,b->memory,NULL);
    memset(b,0,sizeof(*b));
}

static VkResult qsync(VkDevice device,QBuffer *b,bool coherent,bool invalidate) {
    if (coherent) return VK_SUCCESS;
    VkMappedMemoryRange r={.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,.memory=b->memory,.size=VK_WHOLE_SIZE};
    return invalidate?vkInvalidateMappedMemoryRanges(device,1,&r):vkFlushMappedMemoryRanges(device,1,&r);
}

static void qbarrier(VkCommandBuffer cb,VkPipelineStageFlags src,VkPipelineStageFlags dst,VkAccessFlags sa,VkAccessFlags da) {
    VkMemoryBarrier b={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=sa,.dstAccessMask=da};
    vkCmdPipelineBarrier(cb,src,dst,0,1,&b,0,NULL,0,NULL);
}

typedef struct {
    VkDevice device; VkQueue queue; VkCommandPool pool; VkCommandBuffer command;
    VkFence fence; VkDescriptorPool descriptors; VkDescriptorSet set; QBuffer buffer;
    bool coherent; uint32_t id; uint32_t multiplier,addend;
    atomic_int *stop; atomic_int pending,error; atomic_uint_fast64_t count;
    uint64_t checked_words;
} QWorker;

static void *qworker(void *arg) {
    QWorker *w=arg;
    const uint32_t words=(uint32_t)(w->buffer.bytes/4);
    w->multiplier=1; w->addend=0;
    while (!atomic_load(w->stop)) {
        VkResult r=vkResetFences(w->device,1,&w->fence);
        if (r!=VK_SUCCESS) { atomic_store(&w->error,r); atomic_store(w->stop,1); break; }
        VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&w->command};
        atomic_store(&w->pending,1);
        r=vkQueueSubmit(w->queue,1,&si,w->fence);
        if (r==VK_SUCCESS) r=vkWaitForFences(w->device,1,&w->fence,VK_TRUE,UINT64_C(10000000000));
        if (r!=VK_SUCCESS) { atomic_store(&w->error,r); atomic_store(w->stop,1); break; }
        atomic_store(&w->pending,0);
        r=qsync(w->device,&w->buffer,w->coherent,true);
        if (r!=VK_SUCCESS) { atomic_store(&w->error,r); atomic_store(w->stop,1); break; }
        for (unsigned d=0;d<32;d++) { w->multiplier*=3; w->addend=w->addend*3+7; }
        uint64_t iteration=atomic_load(&w->count)+1;
        uint32_t stride=iteration%256==0?1:16384;
        for (uint32_t i=0;i<words;i+=stride) {
            w->checked_words++;
            if (w->buffer.map[i]!=(i^w->id)*w->multiplier+w->addend) {
                atomic_store(&w->error,INT32_MIN); atomic_store(w->stop,1); break;
            }
        }
        atomic_store(&w->count,iteration);
    }
    if (!atomic_load(&w->pending) && !atomic_load(&w->error)) {
        for (uint32_t i=0;i<words;i++) {
            w->checked_words++;
            if (w->buffer.map[i]!=(i^w->id)*w->multiplier+w->addend) { atomic_store(&w->error,INT32_MIN); break; }
        }
    }
    return NULL;
}

static unsigned qduration(void) {
    char path[256]; snprintf(path,sizeof(path),"%s-%d.cfg",BENCH_GO_PATH,getpid());
    FILE *f=fopen(path,"r");
    if (!f) return 2;
    unsigned seconds=0; char extra=0;
    int n=fscanf(f,"seconds=%u%c",&seconds,&extra); int tail=fgetc(f); fclose(f);
    if (n!=2 || extra!='\n' || tail!=EOF || seconds<1 || seconds>1800) return 0;
    return seconds;
}

static uint16_t qhalf(int x) {
    /* Exact IEEE binary16 encodings for the fixture x/8, x in [-3,3]. */
    static const uint16_t h[4]={0,0x3000,0x3400,0x3600};
    return h[x<0?-x:x]|(x<0?0x8000:0);
}

static void run_qualification(VkPhysicalDevice physical,VkDevice device,VkQueue queue,VkQueue queue2,
        uint32_t family,uint32_t type,bool coherent,const VkPhysicalDeviceProperties *props,
        uint32_t timestamp_bits,VkPipeline compute,VkPipelineLayout layout,
        VkDescriptorSetLayout descriptor_layout,bool fp16) {
    QBuffer src={0},dst={0},matrix={0},fragments[24]={{0}};
    QWorker workers[2]={{0}}; pthread_t threads[2]; unsigned started=0;
    atomic_int stop=0;
    VkCommandPool pool=VK_NULL_HANDLE; VkCommandBuffer cb=VK_NULL_HANDLE;
    VkFence fence=VK_NULL_HANDLE; VkQueryPool queries=VK_NULL_HANDLE;
    VkDescriptorPool dp=VK_NULL_HANDLE; VkShaderModule shader=VK_NULL_HANDLE; VkPipeline pipeline=VK_NULL_HANDLE;
    bool stamps=timestamp_bits && props->limits.timestampPeriod>0;
    unsigned seconds=qduration();
    if (!seconds) { report("FAIL invalid qualification configuration"); failures++; return; }
    report("QUALIFICATION_BEGIN stress_seconds=%u queues=%u GEMM_is_reference_kernel=1 INT8_is_packed_I32_accumulate_not_dot=1",seconds,queue2?2:1);
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    QCALL(vkCreateFence(device,&fi,NULL,&fence));
    const uint64_t deadlines[]={0,1,1000,1000000};
    for (unsigned i=0;i<4;i++) {
        uint64_t a=clock_ns(CLOCK_MONOTONIC);
        VkResult r=vkWaitForFences(device,1,&fence,VK_TRUE,deadlines[i]);
        uint64_t b=clock_ns(CLOCK_MONOTONIC);
        report("TIMEOUT unsignaled=1 requested_ns=%llu elapsed_ns=%llu result=%d",(unsigned long long)deadlines[i],(unsigned long long)(b-a),r);
        if (r!=VK_TIMEOUT) { failures++; goto done; }
    }
    VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,.queueFamilyIndex=family};
    QCALL(vkCreateCommandPool(device,&pi,NULL,&pool));
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    QCALL(vkAllocateCommandBuffers(device,&ca,&cb));
    if (stamps) {
        VkQueryPoolCreateInfo qi={.sType=VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,.queryType=VK_QUERY_TYPE_TIMESTAMP,.queryCount=2};
        QCALL(vkCreateQueryPool(device,&qi,NULL,&queries));
    }
    /* At most 2*64 MiB. Copies are ordered and use valid mapped allocations. */
    const VkDeviceSize copy_bytes=UINT64_C(64)*1024*1024;
    if (!qbuffer(device,type,copy_bytes,&src)||!qbuffer(device,type,copy_bytes,&dst)) goto done;
    for (uint32_t i=0;i<copy_bytes/4;i++) src.map[i]=i*2654435761u+17u;
    QCALL(qsync(device,&src,coherent,false));
    const unsigned copies[]={1,16,128,512};
    for (unsigned test=0;test<4;test++) for(unsigned round=0;round<7;round++) {
        QCALL(vkResetCommandPool(device,pool,0)); QCALL(vkResetFences(device,1,&fence));
        VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
        QCALL(vkBeginCommandBuffer(cb,&bi));
        qbarrier(cb,VK_PIPELINE_STAGE_HOST_BIT|VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_ACCESS_HOST_WRITE_BIT|VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT);
        if (stamps) { vkCmdResetQueryPool(cb,queries,0,2); vkCmdWriteTimestamp(cb,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,queries,0); }
        VkBufferCopy region={.size=copy_bytes};
        for(unsigned i=0;i<copies[test];i++) {
            if(i) qbarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_WRITE_BIT);
            vkCmdCopyBuffer(cb,src.buffer,dst.buffer,1,&region);
        }
        qbarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT);
        if (stamps) vkCmdWriteTimestamp(cb,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,queries,1);
        QCALL(vkEndCommandBuffer(cb));
        VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
        gpu_work_may_be_pending=true;
        uint64_t a=clock_ns(CLOCK_MONOTONIC);
        VkResult submitted=vkQueueSubmit(queue,1,&si,fence);
        VkResult zero=submitted==VK_SUCCESS?vkWaitForFences(device,1,&fence,VK_TRUE,0):VK_NOT_READY;
        VkResult waited=submitted==VK_SUCCESS?vkWaitForFences(device,1,&fence,VK_TRUE,UINT64_C(10000000000)):VK_NOT_READY;
        uint64_t b=clock_ns(CLOCK_MONOTONIC);
        QCALL(submitted); QCALL(waited); gpu_work_may_be_pending=false;
        uint64_t ticks[2]={0},gpu_ns=0;
        if(stamps) {
            QCALL(vkGetQueryPoolResults(device,queries,0,2,sizeof(ticks),ticks,8,VK_QUERY_RESULT_64_BIT));
            uint64_t mask=timestamp_bits>=64?UINT64_MAX:((UINT64_C(1)<<timestamp_bits)-1);
            gpu_ns=(uint64_t)(((ticks[1]-ticks[0])&mask)*(double)props->limits.timestampPeriod);
        }
        QCALL(qsync(device,&dst,coherent,true));
        uint32_t mismatches=0;
        for(uint32_t i=0;i<copy_bytes/4;i++) mismatches+=dst.map[i]!=src.map[i];
        report("COPY phase=%s copies=%u index=%u bytes_per_copy=%llu wall_ns=%llu gpu_ns=%llu zero_timeout_result=%d mismatches=%u",round<2?"warmup":"warm",copies[test],round,(unsigned long long)copy_bytes,(unsigned long long)(b-a),(unsigned long long)gpu_ns,zero,mismatches);
        if(stamps && (!gpu_ns || gpu_ns>b-a+100000)) report("TIMESTAMP_UNTRUSTED case=copy GPU_ns_outside_CPU_envelope=1");
        if(mismatches || (zero!=VK_TIMEOUT && zero!=VK_SUCCESS) || b<=a) { failures++; goto done; }
    }
    qfree(device,&src); qfree(device,&dst);
    /* Mixed sizes, free alternate allocations, then fill holes. No GPU owns them. */
    for(unsigned i=0;i<24;i++) if(!qbuffer(device,type,UINT64_C(16384)<<(i%10),&fragments[i])) goto done;
    for(unsigned i=1;i<24;i+=2) qfree(device,&fragments[i]);
    for(unsigned i=1;i<24;i+=2) if(!qbuffer(device,type,UINT64_C(32768)<<(i%8),&fragments[i])) goto done;
    for(unsigned i=0;i<24;i++) { fragments[i].map[0]=i+17; if(fragments[i].map[0]!=i+17) { failures++; goto done; } qfree(device,&fragments[i]); }
    report("FRAGMENTATION allocated=24 holes=12 reallocated=12 retained=0 status=passed bounded_bytes_below=134217728");
    if(!qbuffer(device,type,UINT64_C(4)*1024*1024,&matrix)) goto done;
    VkDescriptorPoolSize ps={.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1};
    VkDescriptorPoolCreateInfo dci={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    QCALL(vkCreateDescriptorPool(device,&dci,NULL,&dp));
    VkDescriptorSet set;
    VkDescriptorSetAllocateInfo dai={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=dp,.descriptorSetCount=1,.pSetLayouts=&descriptor_layout};
    QCALL(vkAllocateDescriptorSets(device,&dai,&set));
    VkDescriptorBufferInfo dbi={.buffer=matrix.buffer,.range=matrix.bytes};
    VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&dbi};
    vkUpdateDescriptorSets(device,1,&wr,0,NULL);
    const uint32_t n=256;
    for(unsigned mode=0;mode<3;mode++) {
        if(mode==1 && !fp16) { report("GEMM precision=FP16 status=unsupported feature_not_enabled=1"); continue; }
        const uint32_t *code=mode==0?gemm32_spv:mode==1?gemm16_spv:gemm8_spv;
        size_t size=mode==0?sizeof(gemm32_spv):mode==1?sizeof(gemm16_spv):sizeof(gemm8_spv);
        VkShaderModuleCreateInfo sci={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=size,.pCode=code};
        QCALL(vkCreateShaderModule(device,&sci,NULL,&shader));
        VkComputePipelineCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=shader,.pName="main"},.layout=layout};
        uint64_t compile_start=clock_ns(CLOCK_MONOTONIC);
        QCALL(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&pci,NULL,&pipeline));
        report("GEMM_PIPELINE mode=%u compile_ns=%llu",mode,(unsigned long long)(clock_ns(CLOCK_MONOTONIC)-compile_start));
        memset(matrix.map,0,(size_t)matrix.bytes);
        for(uint32_t i=0;i<n*n;i++) {
            int av=(int)((i/n+i%n)%7)-3,bv=(int)((i/n*3+i%n)%7)-3;
            if(mode==0) { float a=av/8.0f,b=bv/8.0f; memcpy(&matrix.map[i],&a,4); memcpy(&matrix.map[n*n+i],&b,4); }
            else if(mode==1) { matrix.map[i/2]|=(uint32_t)qhalf(av)<<(16*(i%2)); matrix.map[n*n+i/2]|=(uint32_t)qhalf(bv)<<(16*(i%2)); }
            else { matrix.map[i/4]|=(uint32_t)(uint8_t)av<<(8*(i%4)); matrix.map[n*n+i/4]|=(uint32_t)(uint8_t)bv<<(8*(i%4)); }
        }
        QCALL(qsync(device,&matrix,coherent,false));
        for(unsigned round=0;round<7;round++) {
            QCALL(vkResetCommandPool(device,pool,0)); QCALL(vkResetFences(device,1,&fence));
            VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
            QCALL(vkBeginCommandBuffer(cb,&bi));
            qbarrier(cb,VK_PIPELINE_STAGE_HOST_BIT|VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_ACCESS_HOST_WRITE_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT);
            if(stamps) { vkCmdResetQueryPool(cb,queries,0,2); vkCmdWriteTimestamp(cb,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,queries,0); }
            uint32_t params[2]={n,0}; vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
            vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
            vkCmdPushConstants(cb,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,8,params); vkCmdDispatch(cb,n/8,n/8,1);
            qbarrier(cb,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT);
            if(stamps) vkCmdWriteTimestamp(cb,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,queries,1);
            QCALL(vkEndCommandBuffer(cb));
            VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
            gpu_work_may_be_pending=true; uint64_t a=clock_ns(CLOCK_MONOTONIC);
            VkResult submitted=vkQueueSubmit(queue,1,&si,fence);
            VkResult waited=submitted==VK_SUCCESS?vkWaitForFences(device,1,&fence,VK_TRUE,UINT64_C(10000000000)):VK_NOT_READY;
            uint64_t b=clock_ns(CLOCK_MONOTONIC); QCALL(submitted); QCALL(waited); gpu_work_may_be_pending=false;
            uint64_t ticks[2]={0},gpu_ns=0;
            if(stamps) { QCALL(vkGetQueryPoolResults(device,queries,0,2,sizeof(ticks),ticks,8,VK_QUERY_RESULT_64_BIT)); gpu_ns=(uint64_t)((ticks[1]-ticks[0])*(double)props->limits.timestampPeriod); }
            QCALL(qsync(device,&matrix,coherent,true));
            uint32_t mismatches=0;
            for(uint32_t row=0;row<n;row++) for(uint32_t col=0;col<n;col++) {
                int expected=0; for(uint32_t k=0;k<n;k++) expected+=((int)((row+k)%7)-3)*((int)((k*3+col)%7)-3);
                if(mode==2) mismatches+=(int32_t)matrix.map[2*n*n+row*n+col]!=expected;
                else { float actual; memcpy(&actual,&matrix.map[2*n*n+row*n+col],4); mismatches+=!__builtin_isfinite(actual)||actual!=expected/64.0f; }
            }
            report("GEMM mode=%u phase=%s index=%u n=%u operations=%llu wall_ns=%llu gpu_ns=%llu mismatches=%u",mode,round<2?"warmup":"warm",round,n,(unsigned long long)2*n*n*n,(unsigned long long)(b-a),(unsigned long long)gpu_ns,mismatches);
            if(mismatches) { failures++; goto done; }
        }
        vkDestroyPipeline(device,pipeline,NULL); pipeline=VK_NULL_HANDLE;
        vkDestroyShaderModule(device,shader,NULL); shader=VK_NULL_HANDLE;
    }
    qfree(device,&matrix); vkDestroyDescriptorPool(device,dp,NULL); dp=VK_NULL_HANDLE;
    if(!queue2) { report("FAIL two compute queues unavailable"); failures++; goto done; }
    for(unsigned i=0;i<2;i++) {
        QWorker *w=&workers[i]; w->device=device; w->queue=i?queue2:queue; w->id=i+101; w->stop=&stop; w->coherent=coherent;
        if(!qbuffer(device,type,UINT64_C(4)*1024*1024,&w->buffer)) goto done;
        for(uint32_t j=0;j<w->buffer.bytes/4;j++) w->buffer.map[j]=j^w->id;
        QCALL(qsync(device,&w->buffer,coherent,false));
        QCALL(vkCreateCommandPool(device,&pi,NULL,&w->pool)); ca.commandPool=w->pool;
        QCALL(vkAllocateCommandBuffers(device,&ca,&w->command));
        QCALL(vkCreateFence(device,&fi,NULL,&w->fence));
        QCALL(vkCreateDescriptorPool(device,&dci,NULL,&w->descriptors)); dai.descriptorPool=w->descriptors;
        QCALL(vkAllocateDescriptorSets(device,&dai,&w->set));
        dbi.buffer=w->buffer.buffer; dbi.range=w->buffer.bytes; wr.dstSet=w->set;
        vkUpdateDescriptorSets(device,1,&wr,0,NULL);
        VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
        QCALL(vkBeginCommandBuffer(w->command,&bi));
        qbarrier(w->command,VK_PIPELINE_STAGE_HOST_BIT|VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_ACCESS_HOST_WRITE_BIT|VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT);
        uint32_t params[2]={3,7}; vkCmdBindPipeline(w->command,VK_PIPELINE_BIND_POINT_COMPUTE,compute);
        vkCmdBindDescriptorSets(w->command,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&w->set,0,NULL);
        vkCmdPushConstants(w->command,layout,VK_SHADER_STAGE_COMPUTE_BIT,0,8,params);
        for(unsigned j=0;j<32;j++) {
            if(j) qbarrier(w->command,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT);
            vkCmdDispatch(w->command,(uint32_t)w->buffer.bytes/4/64,1,1);
        }
        qbarrier(w->command,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT);
        QCALL(vkEndCommandBuffer(w->command));
    }
    uint64_t stress_start=clock_ns(CLOCK_MONOTONIC),last=stress_start;
    for(unsigned i=0;i<2;i++) {
        int err=pthread_create(&threads[i],NULL,qworker,&workers[i]);
        if(err) { report("FAIL pthread_create err=%d",err); failures++; atomic_store(&stop,1); goto done; }
        started++;
    }
    while(!atomic_load(&stop) && clock_ns(CLOCK_MONOTONIC)-stress_start<(uint64_t)seconds*1000000000) {
        sleep(1); uint64_t now=clock_ns(CLOCK_MONOTONIC);
        if(now-last>=UINT64_C(15000000000)) {
            report("STRESS_HEARTBEAT elapsed_ns=%llu queue0_submissions=%llu queue1_submissions=%llu",(unsigned long long)(now-stress_start),(unsigned long long)atomic_load(&workers[0].count),(unsigned long long)atomic_load(&workers[1].count)); last=now;
        }
    }
    atomic_store(&stop,1);
    for(unsigned i=0;i<started;i++) if(pthread_join(threads[i],NULL)) { failures++; gpu_work_may_be_pending=true; }
    started=0;
    for(unsigned i=0;i<2;i++) {
        QWorker *w=&workers[i];
        report("STRESS queue=%u elapsed_ns=%llu submissions=%llu checked_words=%llu error=%d pending=%d",i,(unsigned long long)(clock_ns(CLOCK_MONOTONIC)-stress_start),(unsigned long long)atomic_load(&w->count),(unsigned long long)w->checked_words,atomic_load(&w->error),atomic_load(&w->pending));
        if(atomic_load(&w->pending)) gpu_work_may_be_pending=true;
        if(atomic_load(&w->error)||!atomic_load(&w->count)) failures++;
    }
done:
    atomic_store(&stop,1);
    for(unsigned i=0;i<started;i++) if(pthread_join(threads[i],NULL)) { failures++; gpu_work_may_be_pending=true; }
    for(unsigned i=0;i<2;i++) if(atomic_load(&workers[i].pending)) gpu_work_may_be_pending=true;
    if(gpu_work_may_be_pending) { report("QUALIFICATION retained_objects=1 uncertain_submission=1 no_cleanup=1"); return; }
    for(unsigned i=0;i<2;i++) {
        QWorker *w=&workers[i];
        if(w->pool) vkDestroyCommandPool(device,w->pool,NULL);
        if(w->fence) vkDestroyFence(device,w->fence,NULL);
        if(w->descriptors) vkDestroyDescriptorPool(device,w->descriptors,NULL);
        qfree(device,&w->buffer);
    }
    if(pipeline) vkDestroyPipeline(device,pipeline,NULL);
    if(shader) vkDestroyShaderModule(device,shader,NULL);
    if(dp) vkDestroyDescriptorPool(device,dp,NULL);
    if(pool) vkDestroyCommandPool(device,pool,NULL);
    if(fence) vkDestroyFence(device,fence,NULL);
    if(queries) vkDestroyQueryPool(device,queries,NULL);
    qfree(device,&src); qfree(device,&dst); qfree(device,&matrix);
    for(unsigned i=0;i<24;i++) qfree(device,&fragments[i]);
    VkPhysicalDeviceMemoryProperties after; inventory_memory(physical,&after);
    report("QUALIFICATION_END failures=%d",failures);
}
#undef QCALL
