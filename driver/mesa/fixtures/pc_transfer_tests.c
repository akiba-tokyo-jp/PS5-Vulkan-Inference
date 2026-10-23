/* SPDX-License-Identifier: MIT */
static unsigned packet_checks;
static void decode(struct radv_cmd_buffer *cmd,uint64_t src,uint64_t dst,uint64_t size,bool clear,bool sync) {
 struct ac_cmdbuf *b=cmd->cs->b;CHECK(b->cdw%7==0);uint64_t remaining=size;
 for(unsigned i=0;i<b->cdw;i+=7) {
  /* Decode numeric AMD fields independently of the encoding macros. */
  CHECK((b->buf[i]>>30)==3 && ((b->buf[i]>>16)&0x3fff)==5 && ((b->buf[i]>>8)&255)==0x50);
  CHECK((b->buf[i]&1)==cmd->state.cond_render.enabled);
  uint64_t bytes=b->buf[i+6]&0x3ffffffu;
  CHECK(bytes<=remaining && ((uint64_t)b->buf[i+4]|((uint64_t)b->buf[i+5]<<32))==dst);
  CHECK(((b->buf[i+1]>>29)&3)==(clear?2u:3u));
  CHECK(((b->buf[i+1]>>20)&3)==3 && ((b->buf[i+6]>>30)&1)==(i==0));
  CHECK(((uint64_t)b->buf[i+2]|((uint64_t)b->buf[i+3]<<32))==src);
  CHECK((b->buf[i+1]>>31)==(sync && i+7==b->cdw && cmd->cs->hw_ip==AMD_IP_GFX));
  remaining-=bytes;dst+=bytes;if(!clear)src+=bytes;packet_checks++;
 }
 CHECK(!remaining);
}
int main(void) {
 struct radv_physical_device pdev={.info={.gfx_level=GFX10_3,.family=CHIP_NAVI21,.cp_dma_use_L2=true}};
 struct radv_device device={&pdev,(void *)1};struct ac_cmdbuf buffer={0};struct radv_cmd_stream stream={&buffer,AMD_IP_GFX};
 struct {unsigned flags;} pool={0};struct radeon_winsys_bo upload={.va=0x100000,.copy_flags=1};
 struct radv_cmd_buffer cmd={.device=&device,.cs=&stream,.upload={&upload}};cmd.vk.pool=(void *)&pool;
 const uint64_t sizes[]={0,4,16,1020,1024,4092,4096,4097,8192,67108832,67108864};
 uint64_t copy_cases=0,fill_cases=0,update_cases=0;
 for(unsigned dedicated=0;dedicated<2;dedicated++)for(unsigned sparse=0;sparse<2;sparse++)
 for(unsigned qf=0;qf<3;qf++)for(unsigned sf=0;sf<4;sf++)for(unsigned df=0;df<4;df++)
 for(unsigned sa=0;sa<4;sa++)for(unsigned da=0;da<4;da++)for(unsigned si=0;si<11;si++) {
  uint64_t size=sizes[si],src=0x100000+sa,dst=0x200000+da;
  pdev.info.has_dedicated_vram=dedicated;pdev.info.cp_dma_supports_sparse=sparse;cmd.qf=qf;stream.hw_ip=qf==1;
  cmd.state.cond_render.enabled=(sf+df+sa)%2;
  memset(&service,0,sizeof(service));buffer.cdw=0;cmd.state.flush_bits=8;cmd.state.dma_is_busy=false;
  bool forced=!sparse && ((sf|df)&2);bool preferred=size>=4096 && (!dedicated || ((sf&1) && (df&1)));
  bool compute=forced || (!(src%4 || dst%4 || size%4) && preferred);
  radv_copy_memory(&cmd,src,dst,size,sf,df);
  CHECK(service.sdma==(qf==2) && service.compute==(qf!=2 && compute));
  if(qf!=2 && !compute && size) {decode(&cmd,src,dst,size,false,false);CHECK(cmd.state.dma_is_busy);}
  else CHECK(buffer.cdw==0);
  copy_cases++;
  if(sa || da || size%4)continue;
  memset(&service,0,sizeof(service));buffer.cdw=0;cmd.state.flush_bits=8;cmd.state.dma_is_busy=false;
  uint32_t flush=radv_fill_memory_internal(&cmd,NULL,dst,size,0xabcdef01,df);
  compute=(!sparse && (df&2)) || (size>=4096 && (!dedicated || (df&1)));
  CHECK(service.sdma==(qf==2) && service.compute==(qf!=2 && compute));
  CHECK(flush==(qf!=2 && compute?7u:0));
  if(qf!=2 && !compute && size) {decode(&cmd,0xabcdef01,dst,size,true,true);CHECK(!cmd.state.dma_is_busy);}
  else CHECK(!buffer.cdw);
  fill_cases++;
  memset(&service,0,sizeof(service));buffer.cdw=0;cmd.state.flush_bits=8;cmd.state.dma_is_busy=false;
  uint32_t data=1;pool.flags=1;radv_update_memory(&cmd,dst,size,&data,df);
  CHECK(service.inline_write==(size>0 && size<1024 && qf!=2));
  CHECK(service.uploads==(size>0 && (size>=1024 || qf==2)));
  if(service.inline_write)CHECK(service.inline_words==size/4 && service.cache_flush==1);
  if(qf==2 && size)CHECK(service.protected_copy);
  update_cases++;
 }
 /* A copy completion wait is a zero-byte synchronization packet, not copy work. */
 memset(&service,0,sizeof(service));buffer.cdw=0;cmd.qf=0;stream.hw_ip=0;cmd.state.dma_is_busy=true;
 radv_cp_dma_wait_for_idle(&cmd);CHECK(buffer.cdw==7 && !(buffer.buf[6]&0x3ffffff) && (buffer.buf[1]>>31)==1);
 unsigned words=buffer.cdw;radv_cp_dma_wait_for_idle(&cmd);CHECK(buffer.cdw==words && !cmd.state.dma_is_busy);
 unsigned gates=0;
 for(unsigned version=0;version<2;version++)for(unsigned queues=0;queues<2;queues++)
 for(unsigned experimental=0;experimental<2;experimental++)for(unsigned compute=0;compute<2;compute++)
 for(unsigned disabled=0;disabled<2;disabled++) {
  pdev.info.sdma_ip_version=version;pdev.info.ip[AMD_IP_SDMA].num_queues=queues;
  pdev.instance.experimental_flags=experimental;pdev.instance.queue_disable_flags=disabled;pdev.compute_enabled=compute;
  CHECK(radv_transfer_queue_enabled(&pdev)==(version && queues && experimental && compute && !disabled));gates++;
 }
 printf("{\"copy_route_cases\":%"PRIu64",\"fill_route_cases\":%"PRIu64",\"update_route_cases\":%"PRIu64",\"decoded_DMA_packets\":%u,\"idle_sync_cases\":2,\"transfer_family_gate_cases\":%u}\n",copy_cases,fill_cases,update_cases,packet_checks,gates);
 return 0;
}
