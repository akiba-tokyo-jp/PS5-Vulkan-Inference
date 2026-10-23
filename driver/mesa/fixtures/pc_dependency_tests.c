/* SPDX-License-Identifier: MIT */
int main(void) {
 struct radv_physical_device pdev={.info={.gfx_level=GFX10_3,.family=CHIP_NAVI21,.cp_dma_use_L2=true}};
 struct radv_device device={&pdev,(void *)1};struct ac_cmdbuf buffer={0};struct radv_cmd_stream stream={&buffer,AMD_IP_GFX};
 struct {unsigned flags;} pool={0};struct radeon_winsys_bo upload={.va=0x100000,.copy_flags=1};
 struct radv_cmd_buffer cmd={.device=&device,.cs=&stream,.upload={&upload}};cmd.vk.pool=(void *)&pool;
 uint64_t cache_cases=0,barrier_cases=0,packet_cases=0;
 for(unsigned i=0;i<10000;i++) {
  memset(&service,0,sizeof(service));delayed=0;cmd.qf=i%2;cmd.state.flush_bits=(i*7919u)&0xffffu;
  unsigned requested=cmd.state.flush_bits,expected=cmd.qf==1?(requested&0x101fu):requested;
  cmd.active_query_flush_bits=0xffffu;cmd.pending_reset_query=true;cmd.state.rb_noncoherent_dirty=true;
  radv_emit_cache_flush(&cmd);
  CHECK(service.cache_flush==(expected!=0) && cmd.state.flush_bits==0);
  if(expected)CHECK(last_cache_bits==expected);
  CHECK(cmd.active_query_flush_bits==(0xffffu&~expected));
  CHECK(cmd.pending_reset_query==(expected==0));
  CHECK(cmd.state.rb_noncoherent_dirty==!(expected&8));
  unsigned count=service.cache_flush;radv_emit_cache_flush(&cmd);CHECK(service.cache_flush==count);
  cmd.state.flush_bits=expected;radv_emit_cache_flush(&cmd);CHECK(service.cache_flush==count+(expected!=0) && delayed==3);cache_cases++;
 }
 VkPipelineStageFlags2 stages[]={VK_PIPELINE_STAGE_2_COPY_BIT,VK_PIPELINE_STAGE_2_CLEAR_BIT,VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT,
  VK_PIPELINE_STAGE_2_BOTTOM_OF_PIPE_BIT,VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT};
 for(unsigned bits=0;bits<64;bits++) {
  VkPipelineStageFlags2 mask=0;for(unsigned i=0;i<6;i++)if(bits&(1u<<i))mask|=stages[i];
  cmd.qf=0;stream.hw_ip=0;cmd.state.dma_is_busy=true;buffer.cdw=0;radv_cp_dma_wait_for_stages(&cmd,mask);
  bool waits=(bits&31)!=0;CHECK(buffer.cdw==(waits?7u:0));
  if(waits)CHECK((buffer.buf[1]>>31)==1 && !(buffer.buf[6]&0x3ffffff));packet_cases++;
 }
 for(unsigned i=0;i<10000;i++) {
  memset(&service,0,sizeof(service));starts=ends=images=meta_begins=meta_ends=sdma_nops=0;gang_src=gang_dst=0;
  cmd.qf=i%3;stream.hw_ip=cmd.qf==1;buffer.cdw=0;cmd.state.flush_bits=0;cmd.state.dma_is_busy=true;
  cmd.state.render.active=i&1;bool inside=(i&2)!=0;cmd.state.meta.inside_meta_op=inside;
  VkMemoryBarrier2 memory={.srcStageMask=VK_PIPELINE_STAGE_2_COPY_BIT,.dstStageMask=VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT,
   .srcAccessMask=VK_ACCESS_2_SHADER_WRITE_BIT,.dstAccessMask=VK_ACCESS_2_SHADER_READ_BIT};
  VkBufferMemoryBarrier2 bo={.srcStageMask=memory.srcStageMask,.dstStageMask=memory.dstStageMask,
   .srcAccessMask=memory.srcAccessMask,.dstAccessMask=memory.dstAccessMask,.offset=16,.size=32};
  struct radv_image img={0};VkImageMemoryBarrier2 image={.image=(VkImage)(uintptr_t)&img,
   .srcStageMask=memory.srcStageMask,.dstStageMask=memory.dstStageMask,.srcAccessMask=memory.srcAccessMask,
   .dstAccessMask=memory.dstAccessMask,.oldLayout=VK_IMAGE_LAYOUT_GENERAL,.newLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,
   .srcQueueFamilyIndex=100,.dstQueueFamilyIndex=(i&4)?101:100,.subresourceRange={.aspectMask=(i&8)?VK_IMAGE_ASPECT_DEPTH_BIT:VK_IMAGE_ASPECT_STENCIL_BIT}};
  VkMemoryRangeBarrierKHR address={.srcStageMask=memory.srcStageMask,.dstStageMask=memory.dstStageMask,
   .srcAccessMask=memory.srcAccessMask,.dstAccessMask=memory.dstAccessMask};
  VkMemoryRangeBarriersInfoKHR ranges={.sType=VK_STRUCTURE_TYPE_MEMORY_RANGE_BARRIERS_INFO_KHR,.memoryRangeBarrierCount=1,.pMemoryRangeBarriers=&address};
  VkDependencyInfo dep={.memoryBarrierCount=1,.pMemoryBarriers=&memory,.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&bo,
   .imageMemoryBarrierCount=i%2,.pImageMemoryBarriers=&image,.pNext=i%3?NULL:&ranges};
  radv_barrier(&cmd,1,&dep,PC_BARRIER);
  CHECK(starts==1 && ends==1 && images==i%2 && meta_begins==!inside && meta_ends==!inside);
  CHECK(gang_src==memory.srcStageMask && gang_dst==memory.dstStageMask);
  CHECK(sdma_nops==(cmd.qf==2) && buffer.cdw==(cmd.qf==2?0u:7u));
  if(images)CHECK(last_src_queue==((i&4)?100u:VK_QUEUE_FAMILY_IGNORED) && last_dst_queue==((i&4)?101u:VK_QUEUE_FAMILY_IGNORED));
  unsigned bits=cmd.state.flush_bits;CHECK(bits&8);CHECK(bits&4);radv_emit_cache_flush(&cmd);
  unsigned count=service.cache_flush;cmd.state.flush_bits=0;radv_emit_cache_flush(&cmd);CHECK(service.cache_flush==count);barrier_cases++;
  uint32_t completion[8];radv_ps5_completion_words(completion,UINT64_C(0x123456789abcd),i);
  CHECK(((completion[0]>>8)&255)==0x49 && ((completion[0]>>16)&0x3fff)==6);
  CHECK(completion[1]==((0x30cu<<12)|(5u<<8)|20u) && completion[2]==0x20000000u);
  CHECK(completion[3]==0x6789abcdu && completion[4]==0x12345u && completion[5]==i && !completion[6] && !completion[7]);packet_cases++;
 }
 /* Keep every actual route helper used; this also checks actual CP fill sync. */
 cmd.qf=0;stream.hw_ip=0;cmd.state.flush_bits=8;buffer.cdw=0;
 CHECK(!radv_fill_memory_internal(&cmd,NULL,0x2000,4,7,1) && buffer.cdw==7);
 printf("{\"actual_cache_merge_cohorts\":%"PRIu64",\"actual_barrier_control_cohorts\":%"PRIu64",\"actual_stage_or_completion_packet_cases\":%"PRIu64",\"additional_runtime_elision\":false}\n",cache_cases,barrier_cases,packet_cases);return 0;
}
