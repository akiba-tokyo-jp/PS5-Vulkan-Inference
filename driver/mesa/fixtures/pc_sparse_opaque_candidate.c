/* SPDX-License-Identifier: MIT
 * Offline candidate only. Production requires an admitted transactional mapper.
 */
static VkResult
pc_sparse_opaque_candidate(struct radv_device *device,const VkSparseImageOpaqueMemoryBindInfo *bind)
{
   struct radv_image *image=bind->image;
   for(uint32_t first=0;first<bind->bindCount;) {
      const VkSparseMemoryBind *base=&bind->pBinds[first];
      uint64_t size=base->size;
      uint32_t next=first+1;
      while(next<bind->bindCount) {
         const VkSparseMemoryBind *b=&bind->pBinds[next];
         if(base->flags || b->flags || base->memory!=b->memory ||
            size>UINT64_MAX-base->resourceOffset || base->resourceOffset+size!=b->resourceOffset ||
            (base->memory && (size>UINT64_MAX-base->memoryOffset || base->memoryOffset+size!=b->memoryOffset)) ||
            b->size>UINT64_MAX-size) break;
         size+=b->size;next++;
      }
      struct radv_device_memory *mem=base->memory;
      VkResult result=radv_bo_virtual_bind(device,&image->vk.base,image->bindings[0].bo,
         base->resourceOffset,size,mem?mem->bo:NULL,base->memoryOffset);
      if(result!=VK_SUCCESS)return result;
      first=next;
   }
   return VK_SUCCESS;
}
