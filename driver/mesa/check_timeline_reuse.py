#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually validate existing Mesa timeline point reuse with CPU-only stubs.

The unchanged allocator and point-reference helpers are extracted from supplied
pinned source. The complete original Intel license is retained in the fixture.
GC completion, native wait/signal behavior and scheduling are not simulated.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from build_checks import require

ROOT = Path(__file__).resolve().parents[2]
PIN = '1ba9874f478657ccf6da72ce55f0260164cc0bd0'

PREFIX = r'''
/* CPU services below are test doubles, not the Vulkan runtime/backend. */
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"timeline check failed at %d: %s\n",__LINE__,#x);exit(1); } } while(0)
#define container_of(p,t,m) ((t *)((char *)(p)-offsetof(t,m)))
#define unlikely(x) (x)
#define p_atomic_inc(p) (++*(p))
#define p_atomic_read(p) (*(p))
#define VK_SUCCESS 0
#define VK_ERROR_OUT_OF_HOST_MEMORY (-1)
#define VK_ERROR_DEVICE_LOST (-4)
#define VK_ERROR_UNKNOWN (-13)
#define VK_SYSTEM_ALLOCATION_SCOPE_DEVICE 1
typedef int VkResult;
struct vk_device { int alloc; };
struct vk_sync;
struct vk_sync_type {
 size_t size;
 VkResult (*reset)(struct vk_device *,struct vk_sync *);
};
struct vk_sync { const struct vk_sync_type *type;uint64_t payload; };
struct list_head { struct list_head *prev,*next; };
static unsigned list_deletes,list_adds;
static void list_inithead(struct list_head *h) { h->next=h->prev=h; }
static bool list_is_empty(const struct list_head *h) { return h->next==h; }
static void list_add(struct list_head *item,struct list_head *head) {
 CHECK(!item->next && !item->prev);item->next=head->next;item->prev=head;
 head->next->prev=item;head->next=item;list_adds++;
}
static void list_del(struct list_head *item) {
 CHECK(item->next && item->prev);item->prev->next=item->next;item->next->prev=item->prev;
 item->prev=item->next=NULL;list_deletes++;
}
#define list_first_entry(h,t,m) container_of((h)->next,t,m)
struct vk_sync_timeline_state {
 uint64_t highest_past,highest_pending;
 uint32_t refcount;
 struct list_head pending_points,free_points;
};
struct vk_sync_timeline_point {
 struct vk_sync_timeline_state *timeline_state;
 struct list_head link;
 uint64_t value;
 int refcount;
 bool pending;
 struct vk_sync sync;
};
struct vk_sync_timeline_type { struct vk_sync_type sync;const struct vk_sync_type *point_sync_type; };
struct vk_sync_timeline { struct vk_sync sync;struct vk_sync_timeline_state *state; };
static struct {
 uint64_t allocation_attempts,allocations,frees,live,peak,init_calls,reset_calls,gc_calls,state_unrefs;
 size_t expected_size;
 bool fail_alloc,fail_init,fail_reset;
 VkResult gc_result;
 void *owned[128];
} services;
static void *vk_zalloc(int *alloc,size_t size,size_t alignment,int scope) {
 CHECK(alloc && alignment==8 && scope==VK_SYSTEM_ALLOCATION_SCOPE_DEVICE);
 CHECK(size==services.expected_size);services.allocation_attempts++;
 if(services.fail_alloc) return NULL;
 void *p=calloc(1,size);CHECK(p);unsigned slot;
 for(slot=0;slot<128 && services.owned[slot];slot++) {} CHECK(slot<128);
 services.owned[slot]=p;services.allocations++;services.live++;
 if(services.live>services.peak) services.peak=services.live;
 return p;
}
static void vk_free(int *alloc,void *p) {
 CHECK(alloc && p);unsigned slot;
 for(slot=0;slot<128 && services.owned[slot]!=p;slot++) {} CHECK(slot<128);
 services.owned[slot]=NULL;services.frees++;CHECK(services.live);services.live--;free(p);
}
static VkResult vk_error(struct vk_device *device,VkResult error) { CHECK(device);return error; }
static VkResult binary_reset(struct vk_device *device,struct vk_sync *sync) {
 CHECK(device && sync);services.reset_calls++;
 if(services.fail_reset) return VK_ERROR_DEVICE_LOST;
 sync->payload=0;return VK_SUCCESS;
}
static VkResult vk_sync_init(struct vk_device *device,struct vk_sync *sync,
                             const struct vk_sync_type *type,unsigned flags,uint64_t value) {
 CHECK(device && sync && type && !flags && !value);services.init_calls++;
 if(services.fail_init) return VK_ERROR_UNKNOWN;
 sync->type=type;sync->payload=0;return VK_SUCCESS;
}
static VkResult vk_sync_reset(struct vk_device *device,struct vk_sync *sync) {
 CHECK(sync->type->reset);return sync->type->reset(device,sync);
}
static VkResult vk_sync_timeline_gc_locked(struct vk_device *device,
                                          struct vk_sync_timeline_state *state,bool drain) {
 CHECK(device && state && !drain);services.gc_calls++;return services.gc_result;
}
static void vk_sync_timeline_state_unref(struct vk_device *device,struct vk_sync_timeline_state *state) {
 CHECK(device && state->refcount>1);state->refcount--;services.state_unrefs++;
}
'''

MAIN = r'''
struct fixture {
 struct vk_device device;
 struct vk_sync_type binary;
 struct vk_sync_timeline_type type;
 struct vk_sync_timeline_state state;
 struct vk_sync_timeline timeline;
};
static uint64_t cases,successful_allocations,warm_point_reuses;
static void setup(struct fixture *f,bool reset) {
 CHECK(!services.live);memset(&services,0,sizeof(services));memset(f,0,sizeof(*f));
 services.expected_size=offsetof(struct vk_sync_timeline_point,sync)+sizeof(struct vk_sync)+64;
 f->binary=(struct vk_sync_type){.size=sizeof(struct vk_sync)+64,.reset=reset?binary_reset:NULL};
 f->type.point_sync_type=&f->binary;f->timeline.sync.type=&f->type.sync;f->timeline.state=&f->state;
 f->state.refcount=1;list_inithead(&f->state.free_points);list_inithead(&f->state.pending_points);
 list_adds=list_deletes=0;
}
static unsigned free_count(struct fixture *f) {
 struct list_head *head=&f->state.free_points,*item=head->next;unsigned count=0;
 while(item!=head) {
  CHECK(item && item->next && item->prev && item->next->prev==item && item->prev->next==item);
  struct vk_sync_timeline_point *point=container_of(item,struct vk_sync_timeline_point,link);
  CHECK(point->refcount==0 && !point->pending && point->timeline_state==&f->state);
  count++;CHECK(count<=services.live);item=item->next;
 }
 return count;
}
static struct vk_sync_timeline_point *allocate(struct fixture *f,uint64_t value) {
 struct vk_sync_timeline_point *point=NULL;uint32_t refs=f->state.refcount;uint64_t gc=services.gc_calls;
 CHECK(vk_sync_timeline_alloc_point_locked(&f->device,&f->timeline,value,&point)==VK_SUCCESS);
 CHECK(point && point->timeline_state==&f->state && point->value==value && point->refcount==1);
 CHECK(point->sync.type==&f->binary && !point->pending);
 CHECK(f->state.refcount==refs+1 && services.gc_calls==gc+1);
 successful_allocations++;return point;
}
static void release(struct fixture *f,struct vk_sync_timeline_point *point) {
 uint32_t refs=f->state.refcount;CHECK(point->refcount==1);
 vk_sync_timeline_unref_point_locked(&f->device,&f->state,point);
 CHECK(point->refcount==0 && f->state.refcount==refs-1);
}
static void finish(struct fixture *f) {
 CHECK(f->state.refcount==1 && free_count(f)==services.live && list_is_empty(&f->state.pending_points));
 while(!list_is_empty(&f->state.free_points)) {
  struct vk_sync_timeline_point *point=list_first_entry(&f->state.free_points,struct vk_sync_timeline_point,link);
  list_del(&point->link);vk_free(&f->device.alloc,point);
 }
 CHECK(!services.live);
}
static void expect_failure(struct fixture *f,VkResult expected) {
 struct vk_sync_timeline_point sentinel={0},*point=&sentinel;
 uint32_t refs=f->state.refcount;unsigned free_before=free_count(f);uint64_t gc=services.gc_calls;
 CHECK(vk_sync_timeline_alloc_point_locked(&f->device,&f->timeline,999,&point)==expected);
 CHECK(point==&sentinel && f->state.refcount==refs && free_count(f)==free_before);
 CHECK(services.gc_calls==gc+1);cases++;
}
static void failures(void) {
 struct fixture f;setup(&f,true);services.gc_result=VK_ERROR_DEVICE_LOST;
 expect_failure(&f,VK_ERROR_DEVICE_LOST);CHECK(!services.allocation_attempts && !services.reset_calls);
 services.gc_result=VK_SUCCESS;services.fail_alloc=true;
 expect_failure(&f,VK_ERROR_OUT_OF_HOST_MEMORY);CHECK(services.allocation_attempts==1 && !services.init_calls);
 services.fail_alloc=false;services.fail_init=true;
 expect_failure(&f,VK_ERROR_UNKNOWN);CHECK(services.allocations==1 && services.frees==1 && !services.live);
 CHECK(services.init_calls==1 && !services.state_unrefs);services.fail_init=false;
 struct vk_sync_timeline_point *point=allocate(&f,7);release(&f,point);
 uint64_t allocations=services.allocations,attempts=services.allocation_attempts;
 unsigned deletes=list_deletes;services.fail_reset=true;
 expect_failure(&f,VK_ERROR_DEVICE_LOST);
 CHECK(point->value==7 && point->refcount==0 && list_deletes==deletes);
 CHECK(list_first_entry(&f.state.free_points,struct vk_sync_timeline_point,link)==point);
 CHECK(services.allocations==allocations && services.allocation_attempts==attempts);
 services.fail_reset=false;CHECK(allocate(&f,99)==point);release(&f,point);cases++;
 finish(&f);
}
static void references(void) {
 struct fixture f;setup(&f,true);struct vk_sync_timeline_point *point=allocate(&f,UINT64_MAX);
 CHECK(f.state.refcount==2);vk_sync_timeline_ref_point_locked(point);vk_sync_timeline_ref_point_locked(point);
 CHECK(point->refcount==3 && f.state.refcount==2);
 for(unsigned i=0;i<2;i++) {
  vk_sync_timeline_unref_point_locked(&f.device,&f.state,point);
  CHECK(point->refcount==(int)(2-i) && f.state.refcount==2 && free_count(&f)==0 && !services.state_unrefs);
 }
 release(&f,point);CHECK(f.state.refcount==1 && free_count(&f)==1 && services.state_unrefs==1);cases++;
 finish(&f);
 setup(&f,false);point=allocate(&f,1);release(&f,point);
 CHECK(allocate(&f,2)==point && services.allocations==1 && services.init_calls==1 && !services.reset_calls);
 release(&f,point);cases++;finish(&f);
}
int main(void) {
 failures();references();struct fixture f;setup(&f,true);
 struct vk_sync_timeline_point *points[64];
 for(unsigned i=0;i<64;i++) points[i]=allocate(&f,i+1);
 CHECK(services.allocations==64 && services.init_calls==64 && services.live==64 && services.peak==64);
 CHECK(f.state.refcount==65 && free_count(&f)==0);
 for(unsigned i=0;i<64;i++) release(&f,points[i]);
 CHECK(f.state.refcount==1 && free_count(&f)==64);cases++;
 uint64_t allocations_before=services.allocations,init_before=services.init_calls;
 for(unsigned cycle=0;cycle<10000;cycle++) {
  unsigned width=cycle%64+1;
  for(unsigned i=0;i<width;i++) {
   struct vk_sync_timeline_point *first=list_first_entry(&f.state.free_points,struct vk_sync_timeline_point,link);
   points[i]=allocate(&f,UINT64_C(1000000)+(uint64_t)cycle*64+i);
   CHECK(points[i]==first && points[i]->sync.payload==0);points[i]->sync.payload=UINT64_MAX;
   warm_point_reuses++;
  }
  CHECK(f.state.refcount==width+1 && free_count(&f)==64-width);
  for(unsigned i=0;i<width;i++) release(&f,points[i]);
  CHECK(f.state.refcount==1 && free_count(&f)==64);
  CHECK(services.allocations==allocations_before && services.init_calls==init_before);
 }
 CHECK(services.reset_calls==warm_point_reuses && services.state_unrefs==warm_point_reuses+64);
 CHECK(list_adds==services.state_unrefs && list_deletes==warm_point_reuses);cases++;
 printf("{\"cases\":%" PRIu64 ",\"warm_cycles\":10000,\"warm_point_reuses\":%" PRIu64
        ",\"high_water_point_allocations\":%" PRIu64 ",\"warm_additional_allocations\":%" PRIu64
        ",\"warm_additional_sync_initializations\":%" PRIu64 ",\"warm_sync_resets\":%" PRIu64
        ",\"warm_suite_gc_calls\":%" PRIu64 ",\"all_successful_point_acquisitions\":%" PRIu64
        ",\"final_owner_state_references\":%u,\"failure_paths\":4,\"GPU_calls\":0}\n",
        cases,warm_point_reuses,services.peak,services.allocations-allocations_before,
        services.init_calls-init_before,services.reset_calls,services.gc_calls,successful_allocations,f.state.refcount);
 finish(&f);return 0;
}
'''


def extract_function(source, marker):
    begin = source.index(marker)
    cursor = source.index('{', begin) + 1
    depth = 1
    while depth:
        depth += (source[cursor] == '{') - (source[cursor] == '}')
        cursor += 1
    return source[begin:cursor] + '\n'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(args):
    source = args.timeline_source.read_text(encoding='utf-8')
    relative = Path('src/vulkan/runtime/vk_sync_timeline.c')
    source_root = args.timeline_source.resolve().parents[3]
    require(args.timeline_source.resolve() == source_root / relative, 'Supply the pinned normal-tree timeline source')
    pinned = subprocess.run(['git', '-C', str(source_root), 'show', PIN + ':' + relative.as_posix()],
                            capture_output=True)
    require(pinned.returncode == 0 and pinned.stdout.decode('utf-8').replace('\r\n', '\n') == source,
            'Timeline source differs from the pinned Mesa revision')
    require(source.startswith('/*'), 'Original source must start with its license')
    license_text = source[:source.index('*/') + 2]
    require('Copyright © 2021 Intel Corporation' in license_text and
            'THE SOFTWARE IS PROVIDED "AS IS"' in license_text and
            'OTHER DEALINGS' in license_text, 'Complete original Intel license required')
    markers = ['static void\nvk_sync_timeline_state_ref(',
               'static VkResult\nvk_sync_timeline_alloc_point_locked(',
               'static void\nvk_sync_timeline_ref_point_locked(',
               'static bool\nvk_sync_timeline_unref_point_no_unref_state_locked(',
               'static void\nvk_sync_timeline_unref_point_locked(']
    extracted = ''.join(extract_function(source, marker) for marker in markers)
    out = args.out.resolve()
    require(out.is_relative_to(ROOT / '.local') and not out.exists(),
            'Use a fresh private output directory below this repository/.local')
    out.mkdir(parents=True)
    fixture = out / 'timeline.c'
    fixture.write_text(license_text + '\n' + PREFIX + extracted + MAIN, encoding='utf-8', newline='\n')
    require(fixture.read_text(encoding='utf-8').startswith(license_text), 'Extracted license changed')
    results = {}
    for mode, flags in [('optimized', []), ('undefined', ['-fsanitize=undefined', '-fno-sanitize-recover=all'])]:
        executable = out / ('timeline-' + mode + '.exe')
        command = [str(args.clang), '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror'] + flags
        command += [str(fixture), '-o', str(executable)]
        compiled = subprocess.run(command, capture_output=True)
        (out / (mode + '-compile.private.log')).write_bytes(compiled.stdout + compiled.stderr)
        (out / (mode + '-command.private.json')).write_text(json.dumps(command, indent=2) + '\n', encoding='utf-8')
        require(compiled.returncode == 0, compiled.stderr.decode(errors='replace')[-3500:])
        executed = subprocess.run([str(executable)], capture_output=True)
        (out / (mode + '-run.private.log')).write_bytes(executed.stdout + executed.stderr)
        require(executed.returncode == 0, executed.stderr.decode(errors='replace')[-3500:])
        results[mode] = json.loads(executed.stdout)
    require(results['optimized'] == results['undefined'], 'Sanitized and ordinary results differ')
    result = dict(schema='ps5-q10-existing-timeline-reuse-host-v1', mesa_revision=PIN, source_matches_pin=True,
                  timeline_source_sha256=sha(args.timeline_source), fixture_sha256=sha(fixture),
                  clang_sha256=sha(args.clang), extracted_function_count=len(markers),
                  original_intel_license_preserved=True, runs=results,
                  gc_and_state_destruction='Controlled service stubs; real GC and final destruction are not tested',
                  runtime_optimization=False, console_execution=False, driver_library_loaded=False,
                  application_relinked=False, CI=False)
    (out / 'result.private.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['timeline-source', 'clang', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    main(parser.parse_args())
