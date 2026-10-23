#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual CPU checks of extracted PS5 granule allocators against a bit oracle.

Applies the candidate patch to a private copy, or extracts an explicitly pinned
composed candidate directly. Bitmap probes count source bitmap element accesses,
including marking; they are not timing measurements.
No native services, driver loading, application relink, console or CI is used.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from build_checks import require

ROOT = Path(__file__).resolve().parents[2]
REL = 'src/amd/vulkan/winsys/ps5/radv_ps5_platform.c'
PATCH = Path(__file__).resolve().parent / 'patches/0009-ps5-granule-word-search.patch'

PREFIX = r'''/* Extracted allocator: Copyright 2026 Mihawk, SPDX-License-Identifier: MIT. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"granule check failed at %d: %s\n",__LINE__,#x);exit(1); } } while(0)
#define MIN2(a,b) ((a)<(b)?(a):(b))
#define MAX2(a,b) ((a)>(b)?(a):(b))
#define DIV_ROUND_UP(n,d) (((n)+(d)-1)/(d))
enum { mtx_plain=0 };
typedef int simple_mtx_t;
static void simple_mtx_init(int *m,int type) { (void)type;*m=1; }
static void simple_mtx_lock(int *m) { CHECK(*m==1);*m=2; }
static void simple_mtx_unlock(int *m) { CHECK(*m==2);*m=1; }
static uint32_t align(uint32_t value,uint32_t alignment) {
 CHECK(alignment && !(alignment & (alignment-1)));return (value+alignment-1)&~(alignment-1);
}
static uint64_t reference_probes,candidate_probes;
static uint64_t *reference_probe(uint64_t *p) { reference_probes++;return p; }
static uint64_t *candidate_probe(uint64_t *p) { candidate_probes++;return p; }
'''

MAIN = r'''
struct fixture {
 struct reference_granules reference;
 struct candidate_granules candidate;
 uint64_t *reference_guard,*candidate_guard;
 unsigned char *bits;
 uint32_t words;
};
static uint64_t checks,random_steps,exhaustive_maps,boundary_cases;
static uint64_t totals[2],maxima[2];
static const uint64_t canary=UINT64_C(0x90ac374ef18b62d5);
static void setup(struct fixture *f,uint32_t count) {
 CHECK(reference_granules_init(&f->reference,UINT64_C(0x4000000000),(uint64_t)count*2097152,2097152));
 CHECK(candidate_granules_init(&f->candidate,UINT64_C(0x4000000000),(uint64_t)count*2097152,2097152));
 CHECK(f->reference.count==count && f->candidate.count==count);
 f->words=DIV_ROUND_UP(count,64);
 f->reference_guard=calloc(f->words+2,sizeof(uint64_t));
 f->candidate_guard=calloc(f->words+2,sizeof(uint64_t));f->bits=calloc(count,1);
 CHECK(f->reference_guard && f->candidate_guard && f->bits);
 free(f->reference.used);free(f->candidate.used);
 f->reference.used=f->reference_guard+1;f->candidate.used=f->candidate_guard+1;
 f->reference_guard[0]=f->candidate_guard[0]=canary;
 f->reference_guard[f->words+1]=f->candidate_guard[f->words+1]=canary;
}
static void destroy(struct fixture *f) {
 free(f->reference_guard);free(f->candidate_guard);free(f->bits);
}
static void verify(struct fixture *f) {
 CHECK(f->reference.lock==1 && f->candidate.lock==1);
 CHECK(f->reference_guard[0]==canary && f->candidate_guard[0]==canary);
 CHECK(f->reference_guard[f->words+1]==canary && f->candidate_guard[f->words+1]==canary);
 CHECK(!memcmp(f->reference.used,f->candidate.used,f->words*sizeof(uint64_t)));
 for(uint32_t bit=0;bit<f->reference.count;bit++)
  CHECK(((f->candidate.used[bit/64]>>(bit%64))&1)==f->bits[bit]);
 checks++;
}
static void seed(struct fixture *f,unsigned pattern) {
 memset(f->reference.used,0,f->words*sizeof(uint64_t));
 memset(f->bits,0,f->reference.count);
 for(uint32_t bit=0;bit<f->reference.count;bit++) {
  bool used=pattern==1 || (pattern==2 && bit%2==0) || (pattern==3 && bit%191<128);
  if(pattern>=4) used=(pattern>>(bit%9))&1;
  if(used) { f->reference.used[bit/64]|=UINT64_C(1)<<(bit%64);f->bits[bit]=1; }
 }
 /* Keep tail bits occupied: operations must preserve bits outside the pool. */
 if(f->reference.count%64)
  f->reference.used[f->words-1]|=UINT64_MAX<<(f->reference.count%64);
 memcpy(f->candidate.used,f->reference.used,f->words*sizeof(uint64_t));
}
static bool oracle_free(struct fixture *f,uint32_t first,uint32_t count) {
 for(uint32_t i=0;i<count;i++) if(f->bits[first+i]) return false;
 return true;
}
static uint32_t oracle_take(struct fixture *f,unsigned kind,uint32_t first,uint32_t count,uint32_t alignment) {
 uint32_t n=f->reference.count;
 if(kind==2) {
  if(!count || first>=n || count>n-first || !oracle_free(f,first,count)) return UINT32_MAX;
 } else {
  if(!count || count>n) return UINT32_MAX;
  alignment=MAX2(alignment,1);
  first=kind==1?(n-count)/alignment*alignment:0;
  for(;;) {
   if(oracle_free(f,first,count)) break;
   if(kind==1) { if(first<alignment) return UINT32_MAX;first-=alignment; }
   else { if(alignment>n-count-first) return UINT32_MAX;first+=alignment; }
  }
 }
 memset(f->bits+first,1,count);return first;
}
static uint32_t operate(struct fixture *f,unsigned kind,uint32_t first,uint32_t count,uint32_t alignment) {
 reference_probes=candidate_probes=0;
 uint32_t a,b,want;
 if(kind==3) {
  CHECK(first<=f->reference.count && count<=f->reference.count-first);
  reference_granules_give(&f->reference,first,count);
  candidate_granules_give(&f->candidate,first,count);
  memset(f->bits+first,0,count);a=b=want=0;
 } else {
  want=oracle_take(f,kind,first,count,alignment);
  if(kind==0) {
   a=reference_granules_take(&f->reference,count,alignment);
   b=candidate_granules_take(&f->candidate,count,alignment);
  } else if(kind==1) {
   a=reference_granules_take_top(&f->reference,count,alignment);
   b=candidate_granules_take_top(&f->candidate,count,alignment);
  } else {
   a=reference_granules_take_at(&f->reference,first,count)?first:UINT32_MAX;
   b=candidate_granules_take_at(&f->candidate,first,count)?first:UINT32_MAX;
  }
 }
 CHECK(a==want && b==want);
 totals[0]+=reference_probes;totals[1]+=candidate_probes;
 maxima[0]=MAX2(maxima[0],reference_probes);maxima[1]=MAX2(maxima[1],candidate_probes);
 verify(f);return b;
}
static void seed_mask(struct fixture *f,unsigned mask) {
 seed(f,0);
 for(uint32_t bit=0;bit<f->reference.count;bit++) if((mask>>bit)&1) {
  f->bits[bit]=1;f->reference.used[bit/64]|=UINT64_C(1)<<(bit%64);
 }
 memcpy(f->candidate.used,f->reference.used,f->words*sizeof(uint64_t));
}
static void exhaustive(void) {
 const uint32_t aligns[]={0,1,2,4,8,16};
 for(uint32_t n=1;n<=9;n++) {
  struct fixture f;setup(&f,n);
  for(unsigned mask=0;mask<(1u<<n);mask++) {
   exhaustive_maps++;
   for(uint32_t count=0;count<=n+1;count++) {
    for(unsigned a=0;a<sizeof(aligns)/sizeof(*aligns);a++) {
     for(unsigned kind=0;kind<2;kind++) {
      seed_mask(&f,mask);
      operate(&f,kind,0,count,aligns[a]);
     }
    }
    for(uint32_t first=0;first<=n+1;first++) {
     seed_mask(&f,mask);
     operate(&f,2,first,count,1);
    }
   }
  }
  destroy(&f);
 }
}
static void boundaries(void) {
 const uint32_t sizes[]={1,2,31,32,63,64,65,127,128,129,1023,1024,1025};
 const uint32_t aligns[]={0,1,2,16,64,256,2048};
 for(unsigned s=0;s<sizeof(sizes)/sizeof(*sizes);s++) {
  uint32_t n=sizes[s];struct fixture f;setup(&f,n);
  const uint32_t counts[]={0,1,2,31,32,63,64,65,n/2,n,n+1,UINT32_MAX};
  const uint32_t starts[]={0,1,31,32,63,64,n-1,n,n+1,UINT32_MAX};
  for(unsigned pattern=0;pattern<4;pattern++) {
   for(unsigned c=0;c<sizeof(counts)/sizeof(*counts);c++) {
    for(unsigned a=0;a<sizeof(aligns)/sizeof(*aligns);a++)
     for(unsigned kind=0;kind<2;kind++) {
      seed(&f,pattern);operate(&f,kind,0,counts[c],aligns[a]);boundary_cases++;
     }
    for(unsigned p=0;p<sizeof(starts)/sizeof(*starts);p++) {
     seed(&f,pattern);operate(&f,2,starts[p],counts[c],1);boundary_cases++;
    }
   }
   for(uint32_t first=0;first<n;first++) {
    uint32_t count=MIN2(n-first,130);seed(&f,pattern);
    operate(&f,3,first,count,1);boundary_cases++;
    operate(&f,2,first,count,1);boundary_cases++;
   }
  }
  destroy(&f);
 }
}
static uint64_t rng;
static uint32_t random32(void) { rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return (uint32_t)rng; }
static void randomized(void) {
 const uint32_t sizes[]={63,64,65,127,128,129,513,1025,2049};
 struct record { uint32_t first,count; };
 for(unsigned sequence=0;sequence<24;sequence++) {
  uint32_t n=sizes[sequence%(sizeof(sizes)/sizeof(*sizes))];struct fixture f;setup(&f,n);seed(&f,0);
  struct record live[2049];unsigned live_count=0;rng=UINT64_C(0xc0149ae2715306b7)+sequence;
  for(unsigned step=0;step<10000;step++) {
   unsigned kind=random32()%4;uint32_t count=random32()%MIN2(n+2,160),first=random32()%(n+2);
   uint32_t alignment=(random32()%5)?1u<<(random32()%12):0;
   if(kind==3 || live_count==2049) {
    if(live_count) {
     unsigned slot=random32()%live_count;struct record r=live[slot];live[slot]=live[--live_count];
     operate(&f,3,r.first,r.count,1);
    } else operate(&f,3,0,0,1);
   } else {
    uint32_t found=operate(&f,kind,first,count,alignment);
    if(found!=UINT32_MAX) live[live_count++]=(struct record){found,count};
   }
   random_steps++;
  }
  while(live_count) {
   struct record r=live[--live_count];operate(&f,3,r.first,r.count,1);
   /* Exact address replay after release must retain its original placement. */
   CHECK(operate(&f,2,r.first,r.count,1)==r.first);operate(&f,3,r.first,r.count,1);
  }
  destroy(&f);
 }
}
static void trace(const char *name,unsigned pattern,unsigned kind,uint32_t first,uint32_t count) {
 struct fixture f;setup(&f,131072);seed(&f,pattern);
 operate(&f,kind,first,count,1);
 CHECK(candidate_probes<reference_probes);
 printf("{\"name\":\"%s\",\"reference_probes\":%" PRIu64 ",\"candidate_probes\":%" PRIu64 "}",
        name,reference_probes,candidate_probes);destroy(&f);
}
int main(void) {
 exhaustive();boundaries();randomized();
 printf("{\"traces\":[");
 trace("dense_exhausted_low",1,0,0,1);printf(",");
 trace("dense_exhausted_top",1,1,0,1);printf(",");
 trace("empty_full_low",0,0,0,131072);printf(",");
 trace("empty_full_top",0,1,0,131072);printf(",");
 trace("empty_full_exact",0,2,0,131072);printf(",");
 trace("free_full",1,3,0,131072);printf(",");
 trace("fragmented_no_64_low",3,0,0,64);printf(",");
 trace("fragmented_no_64_top",3,1,0,64);
 printf("],\"operations\":%" PRIu64 ",\"exhaustive_maps\":%" PRIu64 ",\"boundary_cases\":%" PRIu64
        ",\"random_steps\":%" PRIu64 ",\"total_reference_probes\":%" PRIu64 ",\"total_candidate_probes\":%" PRIu64
        ",\"max_reference_probes\":%" PRIu64 ",\"max_candidate_probes\":%" PRIu64 ",\"GPU_calls\":0}\n",
        checks,exhaustive_maps,boundary_cases,random_steps,totals[0],totals[1],maxima[0],maxima[1]);
 return 0;
}
'''


def extract(text, label):
    begin = text.index('struct radv_ps5_granules {')
    end = text.index('/* The device-memory region:', begin)
    code = text[begin:end].replace('radv_ps5_granules', label + '_granules')
    code, accesses = re.subn(r'g->used\[([^\]]+)\]',
                            lambda m: '*' + label + '_probe(&g->used[' + m[1] + '])', code)
    require(accesses >= 3, 'Allocator bitmap accesses were not extracted')
    return code, accesses


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(args):
    out = args.out.resolve()
    require(out.is_relative_to(ROOT / '.local'), 'Output must be private below this repository/.local')
    require(not out.exists(), 'Use a fresh output directory')
    control_sha256 = sha(args.platform_source)
    if args.expected_control_sha256:
        require(control_sha256 == args.expected_control_sha256, 'Control source SHA-256 mismatch')
    if args.candidate_source:
        require(args.expected_control_sha256 and args.expected_candidate_sha256,
                'Direct candidate extraction requires exact control and candidate SHA-256 pins')
        candidate_path = args.candidate_source.resolve()
        candidate_sha256 = sha(candidate_path)
        require(candidate_sha256 == args.expected_candidate_sha256,
                'Candidate source SHA-256 mismatch')
    out.mkdir(parents=True)
    original = args.platform_source.read_text(encoding='utf-8')
    patch = None
    if args.candidate_source:
        candidate = candidate_path.read_text(encoding='utf-8')
    else:
        candidate_path = out / 'source' / REL
        candidate_path.parent.mkdir(parents=True)
        candidate_path.write_text(original, encoding='utf-8', newline='\n')
        patch = args.patch.resolve()
        apply = ['git', 'apply', '--directory', (out / 'source').relative_to(ROOT).as_posix(), str(patch)]
        for command in [apply[:2] + ['--check'] + apply[2:], apply]:
            result = subprocess.run(command, cwd=ROOT, capture_output=True)
            require(result.returncode == 0, result.stderr.decode(errors='replace')[-3500:])
        candidate_sha256 = sha(candidate_path)
        if args.expected_candidate_sha256:
            require(candidate_sha256 == args.expected_candidate_sha256,
                    'Patched candidate source SHA-256 mismatch')
        candidate = candidate_path.read_text(encoding='utf-8')
    reference, reference_accesses = extract(original, 'reference')
    changed, candidate_accesses = extract(candidate, 'candidate')
    fixture = out / 'granules.c'
    fixture.write_text(PREFIX + reference + changed + MAIN, encoding='utf-8', newline='\n')
    executable = out / 'granules.exe'
    command = [str(args.clang), '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
               str(fixture), '-o', str(executable)]
    compile_result = subprocess.run(command, capture_output=True)
    (out / 'compile.private.log').write_bytes(compile_result.stdout + compile_result.stderr)
    require(compile_result.returncode == 0, compile_result.stderr.decode(errors='replace')[-3500:])
    execution = subprocess.run([str(executable)], capture_output=True)
    (out / 'run.private.log').write_bytes(execution.stdout + execution.stderr)
    require(execution.returncode == 0, execution.stderr.decode(errors='replace')[-3500:])
    require(sha(args.platform_source) == control_sha256, 'Control source changed during check')
    require(sha(candidate_path) == candidate_sha256, 'Candidate source changed during check')
    result = dict(schema='ps5-granule-allocator-host-v1', actual_functions=json.loads(execution.stdout),
                  control_source_sha256=control_sha256, candidate_source_sha256=candidate_sha256,
                  candidate_mode='direct-composed-source' if args.candidate_source else 'private-patch-copy',
                  patch_sha256=sha(patch) if patch else None,
                  fixture_sha256=sha(fixture), clang_sha256=sha(args.clang),
                  instrumented_access_sites=dict(reference=reference_accesses, candidate=candidate_accesses),
                  oracle='Independent byte-per-granule exhaustive aligned-placement model',
                  probe_unit='One source bitmap element access, including marking',
                  alignment_scope='Power-of-two alignments and zero normalization, matching Mesa align()',
                  metadata='Existing one-bit-per-granule bitmap, no additional persistent metadata',
                  console_execution=False, driver_library_loaded=False, application_relinked=False, CI=False)
    (out / 'result.private.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    (out / 'compile-command.private.json').write_text(json.dumps(command, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['platform-source', 'clang', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--patch', type=Path, default=PATCH)
    parser.add_argument('--candidate-source', type=Path,
                        help='Extract this exact platform file instead of applying --patch')
    parser.add_argument('--expected-control-sha256')
    parser.add_argument('--expected-candidate-sha256')
    main(parser.parse_args())
