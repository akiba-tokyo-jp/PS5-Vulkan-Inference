#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check actual PS5 planning functions on CPU; no driver or GPU is loaded."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from build_checks import require

PREFIX=r'''
/* Extracted upstream functions: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"plan fixture: %s at %d\n",#x,__LINE__);exit(1); } } while (0)
#define VK_SUCCESS 0
#define VK_ERROR_OUT_OF_HOST_MEMORY (-1)
#define RADV_PS5_SUBMIT_MAX_DW ((1u<<20)-64)
#define RADV_PS5_COMPLETION_WORDS 8
typedef int VkResult;
struct util_dynarray {void *data;unsigned size,capacity;bool stack;};
static unsigned allocations,live,fail_at;
static void util_dynarray_init_from_stack(struct util_dynarray *a,void *p,unsigned n) {*a=(struct util_dynarray){p,0,n,true};}
static void *util_dynarray_ensure_cap(struct util_dynarray *a,unsigned n) {
 if(n>a->capacity){allocations++;if(fail_at==allocations)return NULL;void *p=malloc(n);CHECK(p);memcpy(p,a->data,a->size);
 if(!a->stack){free(a->data);live--;}a->data=p;a->capacity=n;a->stack=false;live++;}return (char*)a->data+a->size;
}
static void util_dynarray_fini(struct util_dynarray *a) {if(!a->stack&&a->data){free(a->data);live--;}*a=(struct util_dynarray){0};}
#define util_dynarray_num_elements(a,t) ((a)->size/sizeof(t))
#define util_dynarray_element(a,t,i) (((t*)(a)->data)+(i))
#define util_dynarray_last_ptr(a,t) util_dynarray_element(a,t,util_dynarray_num_elements(a,t)-1)
#define util_dynarray_append(a,v) do {__typeof__(v) value=(v);void *p=util_dynarray_ensure_cap(a,(a)->size+sizeof(value));CHECK(p);memcpy(p,&value,sizeof(value));(a)->size+=sizeof(value);}while(0)
#define util_dynarray_foreach(a,t,p) for(t *p=(t*)(a)->data;p<(t*)((char*)(a)->data+(a)->size);p++)
struct ac_cmdbuf {uint32_t *buf;uint32_t cdw,max_dw;};
struct radv_ps5_cs_chunk {uint32_t *words;uint32_t cdw,max_dw;bool starts_submission;};
struct radv_ps5_cs {struct ac_cmdbuf base;struct util_dynarray chunks;bool buf_starts_submission;uint32_t words_in_chunks;VkResult status;};
struct radv_winsys_submit_info {unsigned cs_count,postamble_count,initial_preamble_count;struct ac_cmdbuf **cs_array,**postamble_cs,**initial_preamble_cs;};
static struct radv_ps5_cs *radv_ps5_cs(struct ac_cmdbuf *base){return (struct radv_ps5_cs*)base;}
static uint64_t radv_ps5_cs_words(const struct radv_ps5_cs *cs){return (uint64_t)cs->words_in_chunks+cs->base.cdw;}
'''

MAIN=r'''
static uint32_t random_state=0x51abc01;
static uint32_t next(void){random_state=random_state*1664525+1013904223;return random_state;}
static void verify(const struct radv_winsys_submit_info *s) {
 struct radv_ps5_submit_plan plan;unsigned before=allocations;
 VkResult result=radv_ps5_submit_plan_init(&plan,s);CHECK(result==VK_SUCCESS);
 if(!s->cs_count){CHECK(!plan.words);radv_ps5_submit_plan_fini(&plan);return;}
 struct radv_ps5_cs_chunk pieces[1024];struct radv_ps5_unit units[1024];uint32_t starts[1024];
 unsigned np=0,nu=0,ns=1,capacity=0;starts[0]=0;
 for(unsigned i=0;i<s->cs_count+s->postamble_count;i++) {
  const struct radv_ps5_cs *cs=radv_ps5_cs(i<s->cs_count?s->cs_array[i]:s->postamble_cs[i-s->cs_count]);
  capacity+=util_dynarray_num_elements(&cs->chunks,struct radv_ps5_cs_chunk)+1;
  unsigned first=np;
  util_dynarray_foreach(&cs->chunks,struct radv_ps5_cs_chunk,p) {if(p->cdw)pieces[np++]=*p;else if(p->starts_submission)pieces[np++]=(struct radv_ps5_cs_chunk){.starts_submission=true};}
  pieces[np++]=(struct radv_ps5_cs_chunk){cs->base.buf,cs->base.cdw,cs->base.max_dw,cs->buf_starts_submission};
  for(unsigned p=first;p<np;p++) {
   if(p==first||pieces[p].starts_submission)units[nu++]=(struct radv_ps5_unit){.first_piece=p};
   units[nu-1].words+=pieces[p].cdw;
  }
 }
 uint64_t preamble=radv_ps5_count_streams(s->initial_preamble_cs,s->initial_preamble_count),count=preamble+8,fill=preamble;
 for(unsigned u=0;u<nu;u++) {
  if(fill>preamble&&fill+units[u].words>RADV_PS5_SUBMIT_MAX_DW-8){units[u].starts_part=true;starts[ns++]=count-8;count+=preamble;fill=preamble;}
  fill+=units[u].words;count+=units[u].words;
 }
 CHECK(plan.words==count&&util_dynarray_num_elements(&plan.pieces,struct radv_ps5_cs_chunk)==np);
 CHECK(util_dynarray_num_elements(&plan.units,struct radv_ps5_unit)==nu&&util_dynarray_num_elements(&plan.starts,uint32_t)==ns);
 for(unsigned p=0;p<np;p++){const struct radv_ps5_cs_chunk *q=util_dynarray_element(&plan.pieces,struct radv_ps5_cs_chunk,p);
 CHECK(q->cdw==pieces[p].cdw&&q->words==pieces[p].words&&q->starts_submission==pieces[p].starts_submission);}
 for(unsigned u=0;u<nu;u++){const struct radv_ps5_unit *q=util_dynarray_element(&plan.units,struct radv_ps5_unit,u);
 CHECK(q->words==units[u].words&&q->first_piece==units[u].first_piece&&q->starts_part==units[u].starts_part);}
 CHECK(!memcmp(plan.starts.data,starts,ns*sizeof(uint32_t)));
 if(capacity<=64)CHECK(allocations==before);
 radv_ps5_submit_plan_fini(&plan);CHECK(!live);
}
int main(void) {
 struct radv_ps5_cs cs[10]={0};struct ac_cmdbuf *streams[10];struct radv_ps5_cs_chunk chunks[10][16]={0};
 for(unsigned k=0;k<50000;k++) {
  for(unsigned i=0;i<10;i++) {
   unsigned n=next()%16;
   for(unsigned j=0;j<n;j++)chunks[i][j]=(struct radv_ps5_cs_chunk){(uint32_t*)(uintptr_t)(j+1),next()%8192,8192,(next()%5)==0};
   cs[i]=(struct radv_ps5_cs){.base={(uint32_t*)(uintptr_t)32,next()%8192,8192},
    .chunks={chunks[i],n*sizeof(chunks[0][0]),sizeof(chunks[i]),true},.buf_starts_submission=(next()%3)==0};
   streams[i]=&cs[i].base;
  }
  struct radv_winsys_submit_info s={.cs_count=next()%8,.postamble_count=next()%3,.initial_preamble_count=1,
   .cs_array=streams,.postamble_cs=streams+8,.initial_preamble_cs=streams+9};
  verify(&s);
 }
 struct radv_winsys_submit_info s={.cs_count=1,.cs_array=streams};
 cs[0]=(struct radv_ps5_cs){.base={NULL,RADV_PS5_SUBMIT_MAX_DW-8,0}};verify(&s);
 cs[0].base.cdw++;struct radv_ps5_submit_plan plan;
 CHECK(radv_ps5_submit_plan_init(&plan,&s)==VK_ERROR_OUT_OF_HOST_MEMORY);radv_ps5_submit_plan_fini(&plan);CHECK(!live);
 cs[0].base.cdw=0;cs[0].status=-4;CHECK(radv_ps5_submit_plan_init(&plan,&s)==-4);radv_ps5_submit_plan_fini(&plan);
 struct radv_ps5_cs_chunk many[65]={0};cs[0]=(struct radv_ps5_cs){.chunks={many,sizeof(many),sizeof(many),true}};
 for(unsigned f=1;f<=3;f++){allocations=0;fail_at=f;CHECK(radv_ps5_submit_plan_init(&plan,&s)==VK_ERROR_OUT_OF_HOST_MEMORY);radv_ps5_submit_plan_fini(&plan);CHECK(!live);}
 fail_at=0;verify(&s);
 puts("{\"actual_planner_reference_cases\":50000,\"boundary_and_allocation_failure_cases\":7,\"small_plan_heap_allocations\":0,\"GPU_calls\":0}");
}
'''


def extract(text,name):
    match=re.search(r'static (?:void|uint64_t|VkResult)\n'+name+r'\(',text)
    require(match,'Missing actual planner function: '+name)
    at=text.index('{',match.start())+1
    depth=1
    while depth:
        depth+=(text[at]=='{')-(text[at]=='}')
        at+=1
    return text[match.start():at]+'\n'


def main(args):
    text=args.patched_source.read_text()
    unit=text[text.index('struct radv_ps5_unit {'):text.index('};',text.index('struct radv_ps5_unit {'))+2]
    plan=text[text.index('#define RADV_PS5_PLAN_STACK_PIECES'):text.index('static void\nradv_ps5_submit_plan_fini')]
    body=PREFIX+unit+'\n'+extract(text,'radv_ps5_stream_pieces')+extract(text,'radv_ps5_count_streams')+plan
    body+=extract(text,'radv_ps5_submit_plan_fini')+extract(text,'radv_ps5_submit_plan_init')+MAIN
    submit=text[text.index('static VkResult\nradv_ps5_cs_submit'):]
    require(submit.index('radv_ps5_submit_plan_init(')<submit.index('simple_mtx_lock('),'Planning must precede queue lock')
    require('util_dynarray_append' not in submit and 'util_dynarray_init(' not in submit,'Metadata allocation under queue lock')
    out=args.out.resolve()
    require(not out.exists(),'Use a fresh output directory')
    out.mkdir(parents=True)
    (out/'plan.c').write_text(body)
    compile=subprocess.run([str(args.clang),'-std=gnu11','-O2','-Wall','-Wextra','-Werror',str(out/'plan.c'),'-o',str(out/'plan.exe')],capture_output=True)
    (out/'compile.private.log').write_bytes(compile.stdout+compile.stderr)
    require(compile.returncode==0,compile.stderr.decode(errors='replace')[-4000:])
    run=subprocess.run([str(out/'plan.exe')],capture_output=True)
    (out/'run.private.log').write_bytes(run.stdout+run.stderr)
    require(run.returncode==0,run.stderr.decode(errors='replace')[-4000:])
    result=json.loads(run.stdout)
    result.update(console_execution=False,driver_library_loaded=False,CI=False)
    (out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('patched-source','clang','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    main(parser.parse_args())
