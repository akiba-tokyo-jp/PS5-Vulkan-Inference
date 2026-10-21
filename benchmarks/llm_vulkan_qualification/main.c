/* SPDX-License-Identifier: GPL-3.0-or-later
 * Native PS5 llama.cpp Vulkan regression runner. No network or app engine.
 * Model weights are supplied separately; nothing is downloaded by this title.
 */
#include "llama.h"
#include "ggml-vulkan.h"
#include "bench_config.h"
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <time.h>
#include <unistd.h>
#include <sys/stat.h>

int sceKernelDebugOutText(int,const char *);
int ps5_klog_capture_stderr(const char *);
static FILE *log_file,*vectors;
static bool healthy=true;
static unsigned offloaded,total_layers;
static bool inference_uncertain;

/* Native titles cannot fork or launch a host debugger. Fail closed if an
 * upstream assertion/backtrace path asks for either operation. mmap is also
 * disabled explicitly; advisory mmap hints are unavailable in this runner. */
pid_t fork(void) { errno=ENOSYS; return -1; }
int execlp(const char *file,const char *arg,...) { (void)file; (void)arg; errno=ENOSYS; return -1; }
int posix_madvise(void *address,size_t bytes,int advice) { (void)address; (void)bytes; (void)advice; return ENOSYS; }

static void report(const char *fmt,...) {
    char line[2048]; va_list args; va_start(args,fmt); vsnprintf(line,sizeof(line),fmt,args); va_end(args);
    fprintf(stderr,"[llm-qualification] %s\n",line); fflush(stderr);
    if(!log_file || fprintf(log_file,"%s\n",line)<0 || fflush(log_file) || fsync(fileno(log_file))) healthy=false;
}
static uint64_t now(void) {
    struct timespec t; if(clock_gettime(CLOCK_MONOTONIC,&t)) return 0;
    return (uint64_t)t.tv_sec*UINT64_C(1000000000)+t.tv_nsec;
}
static uint64_t hash_bytes(const void *ptr,size_t count) {
    const unsigned char *p=ptr; uint64_t h=UINT64_C(14695981039346656037);
    for(size_t i=0;i<count;i++) h=(h^p[i])*UINT64_C(1099511628211);
    return h;
}
static void library_log(enum ggml_log_level level,const char *text,void *unused) {
    (void)unused;
    const char *p=strstr(text,"offloaded ");
    if(p) sscanf(p,"offloaded %u/%u layers to GPU",&offloaded,&total_layers);
    char copy[1536]; snprintf(copy,sizeof(copy),"%s",text);
    for(char *q=copy;*q;q++) if(*q=='\n'||*q=='\r') *q=' ';
    report("LIB level=%d %s",level,copy);
}
static void memory(const char *phase) {
    size_t free_bytes=0,total_bytes=0;
    ggml_backend_vk_get_device_memory(0,&free_bytes,&total_bytes);
    report("MEMORY phase=%s free_bytes=%llu total_bytes=%llu",phase,(unsigned long long)free_bytes,(unsigned long long)total_bytes);
}
static llama_token best_token(const float *v,int n) {
    llama_token best=0;
    for(int i=0;i<n;i++) { if(!__builtin_isfinite(v[i])) return -1; if(v[i]>v[best]) best=i; }
    return best;
}

static bool run_llm(void) {
    const char *model_path="/app0/ai-runtime/driver-qualification/stories15M-q4_0.gguf";
    struct stat st;
    if(stat(model_path,&st)||st.st_size!=19077344) { report("FAIL model_fixture_size errno=%d",errno); return false; }
    report("MODEL bytes=19077344 sha256=66967fbece6dbe97886593fdbb73589584927e29119ec31f08090732d1861739 host_full_readback_required=1");
    llama_log_set(library_log,NULL); ggml_log_set(library_log,NULL);
    llama_backend_init();
    ggml_backend_dev_t gpu=ggml_backend_dev_by_type(GGML_BACKEND_DEVICE_TYPE_GPU);
    if(!gpu || !strstr(ggml_backend_dev_name(gpu),"Vulkan")) { report("FAIL Vulkan_GPU_unavailable"); return false; }
    report("BACKEND name=%s description=%s",ggml_backend_dev_name(gpu),ggml_backend_dev_description(gpu));
    ggml_backend_dev_t devices[]={gpu,NULL};
    struct llama_model_params mp=llama_model_default_params();
    mp.devices=devices; mp.n_gpu_layers=99; mp.split_mode=LLAMA_SPLIT_MODE_NONE;
    mp.load_mode=LLAMA_LOAD_MODE_NONE; mp.check_tensors=true;
    uint64_t load_start=now();
    struct llama_model *model=llama_model_load_from_file(model_path,mp);
    if(!model) { report("FAIL model_load"); return false; }
    if(!offloaded || offloaded!=total_layers) { report("FAIL full_layer_offload actual=%u total=%u",offloaded,total_layers); return false; }
    report("MODEL_READY load_ns=%llu offloaded=%u total=%u input_embedding_and_control_can_use_CPU=1",(unsigned long long)(now()-load_start),offloaded,total_layers);
    memory("model_loaded");
    struct llama_context_params cp=llama_context_default_params();
    cp.n_ctx=128; cp.n_batch=64; cp.n_ubatch=64; cp.n_threads=4; cp.n_threads_batch=4;
    cp.offload_kqv=true; cp.op_offload=true; cp.no_perf=false;
    cp.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_DISABLED;
    struct llama_context *ctx=llama_init_from_model(model,cp);
    if(!ctx) { report("FAIL context_init"); return false; }
    const struct llama_vocab *vocab=llama_model_get_vocab(model); int nv=llama_vocab_n_tokens(vocab);
    if(nv<=0 || nv>100000) { report("FAIL invalid_vocab"); return false; }
    const char *prompt="Once upon a time there was a little girl who lived near a quiet forest. Every morning she opened the window and watched the birds. One day she found a small blue box beside the old tree. She carried it home and asked her friend to help her open it. Inside the box they saw a bright star and a note. The note said that kindness would guide them on a wonderful journey.";
    llama_token prompt_tokens[256]; int nt=llama_tokenize(vocab,prompt,(int)strlen(prompt),prompt_tokens,256,true,false);
    if(nt<64) { report("FAIL prompt_too_short tokens=%d",nt); return false; }
    const size_t vector_bytes=(size_t)nv*sizeof(float),round_bytes=vector_bytes*33;
    float *saved=malloc(round_bytes); if(!saved) { report("FAIL vector_storage_allocate"); return false; }
    llama_token forced[32]={0}; uint64_t first_hash=0;
    report("CONFIG prefill_tokens=64 decode_tokens=32 context=128 KV_type_K=%d KV_type_V=%d vocabulary=%d prompt_fnv64=%016llx GPU_rounds=7 warmup_rounds=2",cp.type_k,cp.type_v,nv,(unsigned long long)hash_bytes(prompt_tokens,64*sizeof(llama_token)));
    memory("context_ready");
    for(unsigned round=0;round<8;round++) {
        bool cpu=round==7;
        if(cpu) {
            llama_free(ctx); llama_model_free(model); ctx=NULL; model=NULL;
            memory("GPU_context_and_model_freed");
            struct llama_model_params cpu_mp=llama_model_default_params();
            cpu_mp.n_gpu_layers=0; cpu_mp.load_mode=LLAMA_LOAD_MODE_NONE; cpu_mp.check_tensors=true;
            ggml_backend_dev_t no_gpus[]={NULL}; cpu_mp.devices=no_gpus;
            model=llama_model_load_from_file(model_path,cpu_mp);
            if(!model) { report("FAIL CPU_reference_model"); return false; }
            cp.offload_kqv=false; cp.op_offload=false;
            ctx=llama_init_from_model(model,cp);
            if(!ctx) { report("FAIL CPU_reference_context"); return false; }
        }
        llama_memory_clear(llama_get_memory(ctx),true);
        if(llama_memory_seq_pos_max(llama_get_memory(ctx),0)!=-1) { report("FAIL KV_clear"); return false; }
        llama_perf_context_reset(ctx);
        struct llama_batch batch=llama_batch_get_one(prompt_tokens,64);
        inference_uncertain=true;
        uint64_t a=now(); int rc=llama_decode(ctx,batch);
        if(rc) { report("FAIL prefill rc=%d retain_until_OS_close=1",rc); return false; }
        llama_synchronize(ctx);
        float *logits=llama_get_logits_ith(ctx,-1);
        uint64_t b=now(); inference_uncertain=false;
        if(!logits) { report("FAIL prefill_logits"); return false; }
        memcpy(saved,logits,vector_bytes);
        llama_token token=best_token(logits,nv); if(token<0) { report("FAIL nonfinite_prefill"); return false; }
        uint64_t decode_start=now(),decode_calls_ns=0;
        llama_token generated[32];
        for(unsigned i=0;i<32;i++) {
            generated[i]=token;
            llama_token input=cpu?forced[i]:token;
            batch=llama_batch_get_one(&input,1);
            uint64_t t=now(); inference_uncertain=true; rc=llama_decode(ctx,batch);
            if(rc) { report("FAIL decode index=%u rc=%d retain_until_OS_close=1",i,rc); return false; }
            llama_synchronize(ctx); logits=llama_get_logits_ith(ctx,-1); inference_uncertain=false;
            decode_calls_ns+=now()-t;
            if(!logits) { report("FAIL decode_logits"); return false; }
            memcpy((unsigned char*)saved+(i+1)*vector_bytes,logits,vector_bytes);
            token=best_token(logits,nv); if(token<0) { report("FAIL nonfinite_decode index=%u",i); return false; }
        }
        uint64_t decode_wall=now()-decode_start;
        uint64_t vector_hash=hash_bytes(saved,round_bytes),token_hash=hash_bytes(generated,sizeof(generated));
        if(round==0) { memcpy(forced,generated,sizeof(forced)); first_hash=vector_hash; }
        bool repeated=cpu || vector_hash==first_hash;
        if(llama_memory_seq_pos_max(llama_get_memory(ctx),0)!=95) { report("FAIL KV_position"); return false; }
        if(fwrite(saved,1,round_bytes,vectors)!=round_bytes || fflush(vectors) || fsync(fileno(vectors))) { report("FAIL vector_file_write"); return false; }
        report("LLM_SAMPLE phase=%s index=%u prefill_tokens=64 decode_tokens=32 prefill_ns=%llu decode_ns=%llu decode_calls_ns=%llu logits_fnv64=%016llx tokens_fnv64=%016llx finite=1 KV_max=95 repeat_identical=%u CPU_teacher_forced=%u vector_bytes=%llu",cpu?"CPU_reference":round<2?"warmup":"warm",round,(unsigned long long)(b-a),(unsigned long long)decode_wall,(unsigned long long)decode_calls_ns,(unsigned long long)vector_hash,(unsigned long long)token_hash,repeated,cpu,(unsigned long long)round_bytes);
        if(!repeated) { report("FAIL GPU_repeat_numerics"); return false; }
        if(!cpu) memory("GPU_round_complete");
        if(!healthy) return false;
    }
    free(saved); llama_free(ctx); llama_model_free(model); llama_backend_free();
    report("LLM_COMPLETE GPU_samples=7 CPU_reference_samples=1 finite=1 repeat_consistency=1 normal_cleanup=1");
    return healthy;
}

int main(void) {
    char log_path[256],go_path[256],vector_path[256];
    snprintf(log_path,sizeof(log_path),"%s-%d.log",BENCH_LOG_PATH,getpid());
    snprintf(go_path,sizeof(go_path),"%s-%d.go",BENCH_GO_PATH,getpid());
    snprintf(vector_path,sizeof(vector_path),"%s-%d-vectors.f32",BENCH_LOG_PATH,getpid());
    int fd=open(log_path,O_WRONLY|O_CREAT|O_EXCL,0644);
    if(fd>=0) log_file=fdopen(fd,"w");
    ps5_klog_capture_stderr("[llm-qualification:stderr]");
    report("BEGIN pid=%d code=llm-vulkan-qualification-v1 build=%s native_title=1 GPU_calls=0",getpid(),BENCH_BUILD_ID);
    bool permit=false; char expected[64]; snprintf(expected,sizeof(expected),"pid=%d\n",getpid());
    for(unsigned i=0;i<120 && healthy;i++) {
        FILE *f=fopen(go_path,"r");
        if(f) { char value[64]={0}; size_t n=fread(value,1,sizeof(value)-1,f); permit=n==strlen(expected)&&!memcmp(value,expected,n)&&fgetc(f)==EOF; fclose(f); break; }
        sleep(1);
    }
    report("native_owner_permit=%u GPU_calls=0",permit);
    bool passed=false;
    if(permit && healthy) {
        int vf=open(vector_path,O_WRONLY|O_CREAT|O_EXCL,0644);
        if(vf>=0) vectors=fdopen(vf,"wb");
        if(vectors) passed=run_llm();
        else report("FAIL vector_file_open errno=%d",errno);
    }
    report("END status=%s failures=%u inference_uncertain=%u",passed?"passed":"failed",passed?0:1,inference_uncertain);
    if(vectors) fclose(vectors);
    if(log_file) fclose(log_file);
    for(;;) sleep(1);
}
