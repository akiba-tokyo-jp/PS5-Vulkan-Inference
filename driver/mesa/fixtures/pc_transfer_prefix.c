/* SPDX-License-Identifier: MIT
 * Host services only. Actual RADV functions and AMD packet headers are inputs.
 */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <inttypes.h>
#include "sid.h"
#include "amd_family.h"
#define CHECK(x) do {if(!(x)){fprintf(stderr,"transfer:%d %s\n",__LINE__,#x);exit(1);}}while(0)
#define MIN2(a,b) ((a)<(b)?(a):(b))
#define AMD_IP_GFX 0
#define AMD_IP_COMPUTE 1
#define AMD_IP_SDMA 2
#define SDMA_UNKNOWN 0
#define RADV_EXPERIMENTAL_TRANSFER_QUEUE 1
#define RADV_QUEUE_DISABLE_TRANSFER 1
#define RADV_QUEUE_GENERAL 0
#define RADV_QUEUE_COMPUTE 1
#define RADV_QUEUE_TRANSFER 2
#define RADV_CMD_FLAG_INV_L2 8
#define RADV_CMD_FLAG_CS_PARTIAL_FLUSH 1
#define RADV_CMD_FLAG_INV_VCACHE 2
#define VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT 1
#define VK_ACCESS_2_SHADER_WRITE_BIT 1
#define VK_COMMAND_POOL_CREATE_PROTECTED_BIT 1
#define VK_ADDRESS_COPY_DEVICE_LOCAL_BIT_KHR 1
#define VK_ADDRESS_COPY_SPARSE_BIT_KHR 2
typedef unsigned VkAddressCopyFlagsKHR;
struct ac_cmdbuf {unsigned cdw;uint32_t buf[4096];};
struct radv_cmd_stream {struct ac_cmdbuf *b;unsigned hw_ip;};
struct radv_instance {unsigned experimental_flags,queue_disable_flags;};
struct radv_physical_device {struct {enum amd_gfx_level gfx_level;enum radeon_family family;
 bool has_dedicated_vram,cp_dma_supports_sparse,cp_dma_use_L2;unsigned sdma_ip_version;
 struct {unsigned num_queues;} ip[3];} info;struct radv_instance instance;bool compute_enabled;};
static const struct radv_instance *radv_physical_device_instance(const struct radv_physical_device *p) {return &p->instance;}
static bool radv_compute_queue_enabled(const struct radv_physical_device *p) {return p->compute_enabled;}
struct radv_device {struct radv_physical_device *pdev;void *ws;};
struct radv_cond_render_state {bool enabled;};
struct radeon_winsys_bo {uint64_t va;unsigned copy_flags;};
struct radv_image {int unused;};
struct radv_cmd_buffer {struct radv_device *device;unsigned qf;
 struct {uint32_t flush_bits;bool dma_is_busy;struct radv_cond_render_state cond_render;} state;
 struct radv_cmd_stream *cs;
 struct {struct {unsigned flags;} *pool;} vk;
 struct {struct radeon_winsys_bo *upload_bo;} upload;};
static struct {unsigned compute,sdma,inline_write,uploads,cache_flush,pfp_sync,trace;
 bool protected_copy;uint64_t inline_words,upload_size;} service;
static struct radv_device *radv_cmd_buffer_device(struct radv_cmd_buffer *c) {return c->device;}
static struct radv_physical_device *radv_device_physical(const struct radv_device *d) {return d->pdev;}
static void radeon_check_space(void *w,struct ac_cmdbuf *b,unsigned n) {CHECK(w && b->cdw+n<4096);}
#define radeon_begin(c) struct radv_cmd_stream *emit_cs=(c)
#define radeon_emit(v) do {CHECK(emit_cs->b->cdw<4096);emit_cs->b->buf[emit_cs->b->cdw++]=(uint32_t)(v);}while(0)
#define radeon_end() ((void)0)
static void ac_emit_cp_pfp_sync_me(struct ac_cmdbuf *b,bool p) {CHECK(b);(void)p;service.pfp_sync++;}
static bool radv_device_fault_detection_enabled(struct radv_device *d) {CHECK(d);return false;}
static void radv_cmd_buffer_trace_emit(struct radv_cmd_buffer *c) {CHECK(c);service.trace++;}
static void radv_emit_cache_flush(struct radv_cmd_buffer *c) {service.cache_flush++;c->state.flush_bits=0;}
static void radv_cmd_buffer_upload_alloc(struct radv_cmd_buffer *c,unsigned size,uint32_t *offset,void *p) {CHECK(c && size && !p);*offset=0;service.uploads++;}
static uint64_t radv_buffer_get_va(struct radeon_winsys_bo *bo) {return bo->va;}
static void radv_utrace_begin_cp_dma_copy_memory(struct radv_cmd_buffer *c,uint64_t size) {(void)c;(void)size;}
static void radv_utrace_end_cp_dma_copy_memory(struct radv_cmd_buffer *c) {(void)c;}
static void radv_sdma_fill_memory(struct radv_device *d,struct radv_cmd_stream *c,uint64_t va,uint64_t size,uint32_t data) {CHECK(d && c);(void)va;(void)size;(void)data;service.sdma++;}
static void radv_compute_fill_memory(struct radv_cmd_buffer *c,uint64_t va,uint64_t size,uint32_t data) {CHECK(c);(void)va;(void)size;(void)data;service.compute++;}
static uint32_t radv_src_access_flush(struct radv_cmd_buffer *c,unsigned stage,unsigned access,unsigned flags,const struct radv_image *image,void *r) {CHECK(c && stage && access && !flags && !r);(void)image;return 4;}
static void radv_sdma_copy_memory(struct radv_device *d,struct radv_cmd_stream *c,uint64_t src,uint64_t dst,uint64_t size,bool protected) {CHECK(d && c);(void)src;(void)dst;(void)size;service.sdma++;service.protected_copy=protected;}
static void radv_compute_copy_memory(struct radv_cmd_buffer *c,uint64_t src,uint64_t dst,uint64_t size) {CHECK(c);(void)src;(void)dst;(void)size;service.compute++;}
static bool radv_cmd_buffer_uses_mec(struct radv_cmd_buffer *c) {return c->cs->hw_ip==AMD_IP_COMPUTE;}
static void ac_emit_cp_write_data(struct ac_cmdbuf *b,unsigned engine,unsigned memory,uint64_t va,uint64_t words,const void *data,bool pred) {CHECK(b && engine==V_371_MICRO_ENGINE && (memory==V_371_MEMORY || memory==V_371_MEM_GRBM) && va && data && !pred);service.inline_write++;service.inline_words=words;}
static void radv_cmd_buffer_upload_data(struct radv_cmd_buffer *c,uint64_t size,const void *data,uint32_t *offset) {CHECK(c && size && data);service.uploads++;service.upload_size=size;*offset=0;}
static VkAddressCopyFlagsKHR radv_get_copy_flags_from_bo(struct radeon_winsys_bo *bo) {return bo->copy_flags;}
