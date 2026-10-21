#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare a parameterized copy of the unchanged native LLM regression harness."""
import argparse
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--model-path',required=True)
p.add_argument('--model-bytes',type=int,required=True)
p.add_argument('--model-sha256',required=True)
p.add_argument('--prefill',type=int,default=64)
p.add_argument('--decode',type=int,default=32)
p.add_argument('--context',type=int,default=128)
a=p.parse_args()
assert 64<=a.prefill<=4096 and 1<=a.decode<=256 and a.context>=a.prefill+a.decode
assert a.model_path.startswith('/app0/driver-qualification/') and '"' not in a.model_path and '..' not in a.model_path
assert len(a.model_sha256)==64 and all(c in '0123456789abcdef' for c in a.model_sha256)
source=Path(__file__).resolve().parent.parent/'llm_vulkan_qualification/main.c'
s=source.read_text()
def replace(old,new):
    global s
    assert old in s,old
    s=s.replace(old,new)
replace('"/app0/driver-qualification/stories15M-q4_0.gguf"','LLM_MODEL_PATH')
replace('st.value.st_size!=19077344','st.value.st_size!=LLM_MODEL_BYTES')
replace('report("MODEL bytes=19077344 sha256=66967fbece6dbe97886593fdbb73589584927e29119ec31f08090732d1861739 host_full_readback_required=1");','report("MODEL bytes=%llu sha256=%s host_full_readback_required=1",(unsigned long long)LLM_MODEL_BYTES,LLM_MODEL_SHA256);')
replace('cp.n_ctx=128; cp.n_batch=64; cp.n_ubatch=64;','cp.n_ctx=LLM_CONTEXT; cp.n_batch=LLM_PREFILL; cp.n_ubatch=LLM_PREFILL;')
replace('llama_token prompt_tokens[256]; int nt=llama_tokenize(vocab,prompt,(int)strlen(prompt),prompt_tokens,256,true,false);','llama_token seed_tokens[256],prompt_tokens[LLM_PREFILL]; int nt=llama_tokenize(vocab,prompt,(int)strlen(prompt),seed_tokens,256,true,false);')
replace('if(nt<64) { report("FAIL prompt_too_short tokens=%d",nt); return false; }','if(nt<64 || nt>256) { report("FAIL prompt_too_short tokens=%d",nt); return false; }\n    for(unsigned i=0;i<LLM_PREFILL;i++) prompt_tokens[i]=seed_tokens[i%(unsigned)nt];')
replace('round_bytes=vector_bytes*33','round_bytes=vector_bytes*(LLM_DECODE+1)')
replace('forced[32]','forced[LLM_DECODE]')
replace('generated[32]','generated[LLM_DECODE]')
replace('prompt_tokens,64','prompt_tokens,LLM_PREFILL')
replace('i<32','i<LLM_DECODE')
replace('round<8','round<LLM_GPU_ROUNDS+1')
replace('round==7','round==LLM_GPU_ROUNDS')
replace('round<2','round<LLM_WARMUP')
replace('!=95','!=(LLM_PREFILL+LLM_DECODE-1)')
old='report("CONFIG prefill_tokens=64 decode_tokens=32 context=128 KV_type_K=%d KV_type_V=%d vocabulary=%d prompt_fnv64=%016llx GPU_rounds=7 warmup_rounds=2",cp.type_k,cp.type_v,nv,(unsigned long long)hash_bytes(prompt_tokens,LLM_PREFILL*sizeof(llama_token)));'
new='report("CONFIG prefill_tokens=%u decode_tokens=%u context=%u KV_type_K=%d KV_type_V=%d vocabulary=%d prompt_fnv64=%016llx GPU_rounds=%u warmup_rounds=%u",LLM_PREFILL,LLM_DECODE,LLM_CONTEXT,cp.type_k,cp.type_v,nv,(unsigned long long)hash_bytes(prompt_tokens,LLM_PREFILL*sizeof(llama_token)),LLM_GPU_ROUNDS,LLM_WARMUP);'
replace(old,new)
replace('prefill_tokens=64 decode_tokens=32 prefill_ns=','prefill_tokens=%u decode_tokens=%u prefill_ns=')
replace('finite=1 KV_max=95 repeat_identical=','finite=1 KV_max=%u repeat_identical=')
replace('round,(unsigned long long)(b-a)','round,LLM_PREFILL,LLM_DECODE,(unsigned long long)(b-a)')
replace('(unsigned long long)token_hash,repeated,cpu','(unsigned long long)token_hash,LLM_PREFILL+LLM_DECODE-1,repeated,cpu')
replace('report("LLM_COMPLETE GPU_samples=7 CPU_reference_samples=1 finite=1 repeat_consistency=1 normal_cleanup=1");','report("LLM_COMPLETE GPU_samples=%u CPU_reference_samples=1 finite=1 repeat_consistency=1 normal_cleanup=1",LLM_GPU_ROUNDS);')
definitions=dict(LLM_MODEL_PATH='"'+a.model_path+'"',LLM_MODEL_BYTES=str(a.model_bytes)+'LL',LLM_MODEL_SHA256='"'+a.model_sha256+'"',LLM_PREFILL=str(a.prefill)+'U',LLM_DECODE=str(a.decode)+'U',LLM_CONTEXT=str(a.context)+'U',LLM_GPU_ROUNDS='3U',LLM_WARMUP='1U')
a.out.mkdir(parents=True,exist_ok=False)
(a.out/'main.c').write_text(''.join('#define '+k+' '+v+'\n' for k,v in definitions.items())+s,encoding='utf-8',newline='\n')
