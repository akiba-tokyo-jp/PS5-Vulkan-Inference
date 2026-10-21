/* SPDX-License-Identifier: GPL-3.0-or-later
 * Isolated same-profile disk/application cache exercise; never a release switch.
 */
static void run_qualification(VkPhysicalDevice physical,VkDevice device,VkQueue queue,VkQueue queue2,
        uint32_t family,uint32_t type,bool coherent,const VkPhysicalDeviceProperties *props,
        uint32_t timestamp_bits,VkPipeline compute,VkPipelineLayout layout,
        VkDescriptorSetLayout descriptor_layout,bool fp16) {
    (void)queue2; (void)compute; (void)fp16; (void)run_common_qualification;
    PFN_vkCreatePipelineCache create=(PFN_vkCreatePipelineCache)vkGetDeviceProcAddr(device,"vkCreatePipelineCache");
    PFN_vkGetPipelineCacheData get=(PFN_vkGetPipelineCacheData)vkGetDeviceProcAddr(device,"vkGetPipelineCacheData");
    PFN_vkDestroyPipelineCache destroy=(PFN_vkDestroyPipelineCache)vkGetDeviceProcAddr(device,"vkDestroyPipelineCache");
    VkPipelineCache rejected=VK_NULL_HANDLE,empty=VK_NULL_HANDLE;
    unsigned char *data=NULL;
    unsigned char *empty_data=NULL,*rejected_data=NULL;
    size_t bytes=0;
    if(!create || !get || !destroy) { report("FAIL cache entry points unavailable"); failures++; return; }
    char uuid[33];
    for(unsigned i=0;i<16;i++) snprintf(uuid+2*i,3,"%02x",props->pipelineCacheUUID[i]);
    report("CACHE_ID uuid=%s vendor=%u device=%u namespace=REVALIDATION_CACHE_NAMESPACE disk_enabled_requested=1 production_activation=0",uuid,props->vendorID,props->deviceID);
    const char *path="/download0/reval-pipeline-REVALIDATION_CACHE_NAMESPACE.bin";
    FILE *input=fopen(path,"rb");
    bool warm=input!=NULL;
    if(input) {
        if(fseek(input,0,SEEK_END) || ftell(input)<32 || ftell(input)>33554432) { fclose(input); failures++; return; }
        bytes=(size_t)ftell(input);
        if(fseek(input,0,SEEK_SET)) { fclose(input); failures++; return; }
        data=malloc(bytes);
        if(!data || fread(data,1,bytes,input)!=bytes) { fclose(input); failures++; free(data); return; }
        if(fclose(input)) { failures++; free(data); return; }
    } else if(errno!=ENOENT) { report("FAIL isolated cache read errno=%d",errno); failures++; return; }
    VkPipelineCacheCreateInfo ci={.sType=VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO,.initialDataSize=bytes,.pInitialData=data};
    QCALL(create(device,&ci,NULL,&revalidation_pipeline_cache));
    size_t loaded_bytes=0; QCALL(get(device,revalidation_pipeline_cache,&loaded_bytes,NULL));
    report("CACHE_START phase=%s input_bytes=%llu imported_serialized_bytes=%llu",warm?"restart":"cold",(unsigned long long)bytes,(unsigned long long)loaded_bytes);
    run_hardware(physical,device,queue,family,type,coherent,props,timestamp_bits,layout,descriptor_layout);
    if(failures || gpu_work_may_be_pending) goto done;
    free(data); data=NULL; bytes=0;
    QCALL(get(device,revalidation_pipeline_cache,&bytes,NULL));
    if(bytes<32 || bytes>33554432) { report("FAIL serialized pipeline cache size=%llu",(unsigned long long)bytes); failures++; goto done; }
    data=malloc(bytes);
    if(!data) { failures++; goto done; }
    QCALL(get(device,revalidation_pipeline_cache,&bytes,data));
    uint32_t header[4]; memcpy(header,data,16);
    bool header_ok=header[0]>=32 && header[0]<=bytes && header[1]==VK_PIPELINE_CACHE_HEADER_VERSION_ONE && header[2]==props->vendorID && header[3]==props->deviceID && !memcmp(data+16,props->pipelineCacheUUID,16);
    report("CACHE_SERIALIZED phase=%s bytes=%llu header_matches=%u",warm?"restart":"cold",(unsigned long long)bytes,header_ok);
    if(!header_ok) { failures++; goto done; }
    if(!warm) {
        int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0644);
        FILE *output=fd<0?NULL:fdopen(fd,"wb");
        if(!output) { if(fd>=0) close(fd); failures++; goto done; }
        bool written=fwrite(data,1,bytes,output)==bytes;
        written=fflush(output)==0 && written;
        written=fsync(fileno(output))==0 && written;
        written=fclose(output)==0 && written;
        if(!written) { report("FAIL isolated pipeline cache write"); failures++; goto done; }
    }
    /* An incompatible UUID is a valid cache-invalidation request, not GPU code. */
    data[16]^=1;
    ci.initialDataSize=bytes; ci.pInitialData=data;
    QCALL(create(device,&ci,NULL,&rejected));
    VkPipelineCacheCreateInfo empty_ci={.sType=VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO};
    QCALL(create(device,&empty_ci,NULL,&empty));
    size_t rejected_bytes=0,empty_bytes=0;
    QCALL(get(device,rejected,&rejected_bytes,NULL));
    QCALL(get(device,empty,&empty_bytes,NULL));
    if(empty_bytes<32 || empty_bytes>33554432 || rejected_bytes!=empty_bytes) {
        report("FAIL incompatible cache differs from independently created empty cache rejected_bytes=%llu empty_bytes=%llu",(unsigned long long)rejected_bytes,(unsigned long long)empty_bytes);
        failures++; goto done;
    }
    empty_data=malloc(empty_bytes); rejected_data=malloc(rejected_bytes);
    if(!empty_data || !rejected_data) { failures++; goto done; }
    QCALL(get(device,empty,&empty_bytes,empty_data));
    QCALL(get(device,rejected,&rejected_bytes,rejected_data));
    bool rejected_exact=rejected_bytes==empty_bytes && !memcmp(empty_data,rejected_data,empty_bytes);
    report("CACHE_INVALID_ID serialized_bytes=%llu empty_serialized_bytes=%llu header_bytes=%u rejected_payload=%u empty_cache_data_exact=%u",(unsigned long long)rejected_bytes,(unsigned long long)empty_bytes,header[0],rejected_exact,rejected_exact);
    if(!rejected_exact) failures++;
    report("CACHE_FEEDBACK phase=%s calls=%u valid=%u application_hits=%u",warm?"restart":"cold",revalidation_cache_calls,revalidation_cache_valid,revalidation_cache_hits);
done:
    if(gpu_work_may_be_pending) { report("CACHE cleanup=retained uncertain_completion=1"); return; }
    if(rejected) destroy(device,rejected,NULL);
    if(empty) destroy(device,empty,NULL);
    if(revalidation_pipeline_cache) destroy(device,revalidation_pipeline_cache,NULL);
    revalidation_pipeline_cache=VK_NULL_HANDLE;
    free(data);
    free(empty_data);
    free(rejected_data);
}
