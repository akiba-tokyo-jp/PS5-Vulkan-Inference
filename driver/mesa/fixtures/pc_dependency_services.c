/* SPDX-License-Identifier: MIT
 * Services for unchanged barrier control flow. Hardware/image semantics are not supplied.
 */
enum rgp_barrier_reason {PC_BARRIER=1};
#define VK_FROM_HANDLE(t,n,h) struct t *n=(struct t *)(uintptr_t)(h)
static unsigned delayed,starts,ends,images,meta_begins,meta_ends,sdma_nops;
static VkPipelineStageFlags2 gang_src,gang_dst;
static uint32_t last_cache_bits,last_src_queue,last_dst_queue;
static void radv_describe_barrier_end_delayed(struct radv_cmd_buffer *c) {CHECK(c);delayed++;}
static void radv_cs_emit_cache_flush(void *ws,struct radv_cmd_stream *cs,enum amd_gfx_level gfx,unsigned *idx,
 uint64_t va,uint32_t bits,uint32_t *sqtt,uint64_t bug) {CHECK(ws && cs && gfx==GFX10_3 && idx && sqtt);(void)va;(void)bug;service.cache_flush++;last_cache_bits=bits;}
static void radv_describe_barrier_start(struct radv_cmd_buffer *c,enum rgp_barrier_reason reason) {CHECK(c && reason==PC_BARRIER);starts++;}
static void radv_describe_barrier_end(struct radv_cmd_buffer *c) {CHECK(c);ends++;}
static void radv_mark_noncoherent_rb(struct radv_cmd_buffer *c) {c->state.rb_noncoherent_dirty=true;}
static enum radv_cmd_flush_bits radv_get_src_access_flush(struct radv_cmd_buffer *c,VkPipelineStageFlags2 stage,
 VkAccessFlags2 access,const struct radv_image *image,const VkImageSubresourceRange *range,const void *next) {
 CHECK(c && stage);(void)image;(void)range;(void)next;return (access&VK_ACCESS_2_SHADER_WRITE_BIT)?RADV_CMD_FLAG_INV_L2:0;
}
static enum radv_cmd_flush_bits radv_get_dst_access_flush(struct radv_cmd_buffer *c,VkPipelineStageFlags2 stage,
 VkAccessFlags2 access,const struct radv_image *image,const VkImageSubresourceRange *range,const void *next) {
 CHECK(c && stage);(void)image;(void)range;(void)next;return (access&VK_ACCESS_2_SHADER_READ_BIT)?RADV_CMD_FLAG_INV_VCACHE:0;
}
static void radv_gang_barrier(struct radv_cmd_buffer *c,VkPipelineStageFlags2 src,VkPipelineStageFlags2 dst) {CHECK(c);gang_src|=src;gang_dst|=dst;}
static void radv_meta_begin(struct radv_cmd_buffer *c) {CHECK(!c->state.meta.inside_meta_op);c->state.meta.inside_meta_op=true;meta_begins++;}
static void radv_meta_end(struct radv_cmd_buffer *c) {CHECK(c->state.meta.inside_meta_op);c->state.meta.inside_meta_op=false;meta_ends++;}
static const void *pc_find_struct(const void *ptr,VkStructureType type) {for(const VkBaseInStructure *p=ptr;p;p=p->pNext)if(p->sType==type)return p;return NULL;}
#define vk_find_struct_const(p,t) pc_find_struct(p,VK_STRUCTURE_TYPE_##t)
static VkImageLayout vk_image_layout_depth_only(VkImageLayout layout) {return layout;}
static VkImageLayout vk_image_layout_stencil_only(VkImageLayout layout) {return layout;}
static void radv_handle_image_transition_separate(struct radv_cmd_buffer *c,struct radv_image *image,
 VkImageLayout old,VkImageLayout new,VkImageLayout old_stencil,VkImageLayout new_stencil,
 uint32_t src,uint32_t dst,const VkImageSubresourceRange *range,const VkSampleLocationsInfoEXT *samples) {
 CHECK(c && image && old==VK_IMAGE_LAYOUT_GENERAL && new==VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL && range);
 (void)old_stencil;(void)new_stencil;(void)samples;images++;last_src_queue=src;last_dst_queue=dst;
}
static void radv_sdma_emit_nop(struct radv_device *d,struct radv_cmd_stream *cs) {CHECK(d && cs);sdma_nops++;}
