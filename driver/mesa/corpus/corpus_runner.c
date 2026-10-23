/* SPDX-License-Identifier: MIT
 * Standalone, model-independent Vulkan corpus runner.
 * Compile on the PC. Execution needs separate owner authorization. */
#define _POSIX_C_SOURCE 200809L
#include <vulkan/vulkan.h>
#include <errno.h>
#include <inttypes.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#if defined(_WIN32)
#include <windows.h>
#endif

struct blob { void *data; size_t size; };
struct buffer { VkBuffer buffer; VkDeviceMemory memory; void *mapped; };

static uint64_t monotonic_ns(void)
{
#if defined(_WIN32)
   LARGE_INTEGER count, frequency;
   if (!QueryPerformanceCounter(&count) || !QueryPerformanceFrequency(&frequency)) return 0;
   return (uint64_t)((long double)count.QuadPart * 1000000000.0L / frequency.QuadPart);
#else
   struct timespec now;
   if (clock_gettime(CLOCK_MONOTONIC, &now)) return 0;
   return (uint64_t)now.tv_sec*UINT64_C(1000000000)+(uint64_t)now.tv_nsec;
#endif
}

static bool read_blob(const char *name, struct blob *blob)
{
   FILE *file = fopen(name, "rb");
   if (!file) return false;
   if (fseek(file, 0, SEEK_END) || ftell(file) <= 0) { fclose(file); return false; }
   long bytes = ftell(file);
   if (bytes > 256 * 1024 * 1024 || fseek(file, 0, SEEK_SET)) { fclose(file); return false; }
   blob->size = (size_t)bytes;
   blob->data = malloc(blob->size);
   bool ok = blob->data && fread(blob->data, 1, blob->size, file) == blob->size;
   fclose(file);
   return ok;
}

static bool number(const char *text, uint32_t *out)
{
   char *end;
   errno = 0;
   unsigned long long value = strtoull(text, &end, 10);
   if (errno || !*text || *text == '-' || *end || value > UINT32_MAX) return false;
   *out = (uint32_t)value;
   return true;
}

static bool create_buffer(VkDevice device, const VkPhysicalDeviceMemoryProperties *properties,
                          VkDeviceSize size, struct buffer *out)
{
   VkBufferCreateInfo info = {.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO, .size=size,
                             .usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};
   if (vkCreateBuffer(device, &info, NULL, &out->buffer) != VK_SUCCESS) return false;
   VkMemoryRequirements required;
   vkGetBufferMemoryRequirements(device, out->buffer, &required);
   uint32_t index;
   for (index=0; index<properties->memoryTypeCount; ++index) {
      VkMemoryPropertyFlags flags=properties->memoryTypes[index].propertyFlags;
      if ((required.memoryTypeBits & (1u<<index)) &&
          (flags & (VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)) ==
          (VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)) break;
   }
   if (index==properties->memoryTypeCount) return false;
   VkMemoryAllocateInfo allocation={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
                                    .allocationSize=required.size, .memoryTypeIndex=index};
   return vkAllocateMemory(device, &allocation, NULL, &out->memory)==VK_SUCCESS &&
          vkBindBufferMemory(device, out->buffer, out->memory, 0)==VK_SUCCESS &&
          vkMapMemory(device, out->memory, 0, VK_WHOLE_SIZE, 0, &out->mapped)==VK_SUCCESS;
}

int main(int argc, char **argv)
{
   if (argc!=12 || strcmp(argv[1], "--run-authorized")) {
      fprintf(stderr,"Usage: corpus_runner --run-authorized shader.spv input-a input-b reference groups m n k count iterations\n");
      return 2;
   }
   uint32_t dimensions[4], groups, iterations;
   if (!number(argv[6], &groups) || !groups || !number(argv[11], &iterations) || !iterations || iterations>100000)
      return 2;
   for (unsigned i=0; i<4; ++i) if (!number(argv[7+i], &dimensions[i])) return 2;
   struct blob shader={0}, input[2]={{0}}, reference={0};
   if (!read_blob(argv[2], &shader) || shader.size%4 || !read_blob(argv[3], &input[0]) ||
       !read_blob(argv[4], &input[1]) || !read_blob(argv[5], &reference)) return 2;

   VkInstance instance=VK_NULL_HANDLE;
   VkDevice device=VK_NULL_HANDLE;
   VkShaderModule module=VK_NULL_HANDLE;
   VkDescriptorSetLayout layout=VK_NULL_HANDLE;
   VkPipelineLayout pipeline_layout=VK_NULL_HANDLE;
   VkPipeline pipeline=VK_NULL_HANDLE;
   VkDescriptorPool descriptors=VK_NULL_HANDLE;
   VkCommandPool commands=VK_NULL_HANDLE;
   VkQueryPool timestamps=VK_NULL_HANDLE;
   VkFence fence=VK_NULL_HANDLE;
   struct buffer buffers[3]={{0}};
   bool uncertain=false;
   int exit_code=1;
#define VK_CHECK(expression) do { VkResult result=(expression); if(result!=VK_SUCCESS) { \
 fprintf(stderr,"Vulkan corpus error: %d at line %d\n",result,__LINE__); goto cleanup; } } while(0)
   VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="Independent PS5 driver corpus",.apiVersion=VK_API_VERSION_1_2};
   VkInstanceCreateInfo instance_info={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
   VK_CHECK(vkCreateInstance(&instance_info,NULL,&instance));
   uint32_t physical_count=0;
   VK_CHECK(vkEnumeratePhysicalDevices(instance,&physical_count,NULL));
   if (!physical_count || physical_count>64) goto cleanup;
   VkPhysicalDevice physical_devices[64];
   VK_CHECK(vkEnumeratePhysicalDevices(instance,&physical_count,physical_devices));
   if (!physical_count || physical_count>64) goto cleanup;
   VkPhysicalDevice physical=physical_devices[0];
   uint32_t family_count=0;
   vkGetPhysicalDeviceQueueFamilyProperties(physical,&family_count,NULL);
   VkQueueFamilyProperties *families=calloc(family_count,sizeof(*families));
   if (!families) goto cleanup;
   vkGetPhysicalDeviceQueueFamilyProperties(physical,&family_count,families);
   uint32_t family=0;
   while(family<family_count && !(families[family].queueFlags&VK_QUEUE_COMPUTE_BIT)) family++;
   if(family==family_count || !families[family].timestampValidBits) { free(families); goto cleanup; }
   uint32_t valid_bits=families[family].timestampValidBits;
   free(families);
   VkPhysicalDeviceProperties properties;
   vkGetPhysicalDeviceProperties(physical,&properties);
   if(groups>properties.limits.maxComputeWorkGroupCount[0] || valid_bits>64 ||
      !isfinite(properties.limits.timestampPeriod) || properties.limits.timestampPeriod<=0) goto cleanup;
   VkPhysicalDeviceMemoryProperties memory;
   vkGetPhysicalDeviceMemoryProperties(physical,&memory);
   VkPhysicalDevice16BitStorageFeatures storage={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_16BIT_STORAGE_FEATURES};
   VkPhysicalDeviceShaderFloat16Int8Features precision={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_FLOAT16_INT8_FEATURES,.pNext=&storage};
   VkPhysicalDeviceFeatures2 features={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,.pNext=&precision};
   vkGetPhysicalDeviceFeatures2(physical,&features);
   /* Enable only supported precision features; unsupported shaders fail creation. */
   float priority=1;
   VkDeviceQueueCreateInfo queue_info={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
   VkDeviceCreateInfo device_info={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.pNext=&precision,.queueCreateInfoCount=1,.pQueueCreateInfos=&queue_info};
   VK_CHECK(vkCreateDevice(physical,&device_info,NULL,&device));
   VkQueue queue;
   vkGetDeviceQueue(device,family,0,&queue);
   for(unsigned i=0;i<3;i++) if(!create_buffer(device,&memory,i<2?input[i].size:reference.size,&buffers[i])) goto cleanup;
   memcpy(buffers[0].mapped,input[0].data,input[0].size);
   memcpy(buffers[1].mapped,input[1].data,input[1].size);
   memset(buffers[2].mapped,0xa5,reference.size);
   VkShaderModuleCreateInfo shader_info={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=shader.size,.pCode=shader.data};
   VK_CHECK(vkCreateShaderModule(device,&shader_info,NULL,&module));
   VkDescriptorSetLayoutBinding bindings[3];
   for(unsigned i=0;i<3;i++) bindings[i]=(VkDescriptorSetLayoutBinding){.binding=i,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT};
   VkDescriptorSetLayoutCreateInfo layout_info={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=3,.pBindings=bindings};
   VK_CHECK(vkCreateDescriptorSetLayout(device,&layout_info,NULL,&layout));
   VkPushConstantRange range={.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT,.size=sizeof(dimensions)};
   VkPipelineLayoutCreateInfo pipeline_layout_info={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&layout,.pushConstantRangeCount=1,.pPushConstantRanges=&range};
   VK_CHECK(vkCreatePipelineLayout(device,&pipeline_layout_info,NULL,&pipeline_layout));
   VkComputePipelineCreateInfo pipeline_info={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=module,.pName="main"},.layout=pipeline_layout};
   VK_CHECK(vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&pipeline_info,NULL,&pipeline));
   VkDescriptorPoolSize pool_size={.type=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=3};
   VkDescriptorPoolCreateInfo pool_info={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&pool_size};
   VK_CHECK(vkCreateDescriptorPool(device,&pool_info,NULL,&descriptors));
   VkDescriptorSetAllocateInfo set_info={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=descriptors,.descriptorSetCount=1,.pSetLayouts=&layout};
   VkDescriptorSet set;
   VK_CHECK(vkAllocateDescriptorSets(device,&set_info,&set));
   VkDescriptorBufferInfo views[3]; VkWriteDescriptorSet writes[3];
   for(unsigned i=0;i<3;i++) {
      views[i]=(VkDescriptorBufferInfo){.buffer=buffers[i].buffer,.range=VK_WHOLE_SIZE};
      writes[i]=(VkWriteDescriptorSet){.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.dstBinding=i,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&views[i]};
   }
   vkUpdateDescriptorSets(device,3,writes,0,NULL);
   VkCommandPoolCreateInfo command_pool_info={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
   VK_CHECK(vkCreateCommandPool(device,&command_pool_info,NULL,&commands));
   VkCommandBufferAllocateInfo command_info={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=commands,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
   VkCommandBuffer command;
   VK_CHECK(vkAllocateCommandBuffers(device,&command_info,&command));
   VkQueryPoolCreateInfo query_info={.sType=VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,.queryType=VK_QUERY_TYPE_TIMESTAMP,.queryCount=2};
   VK_CHECK(vkCreateQueryPool(device,&query_info,NULL,&timestamps));
   VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
   VK_CHECK(vkBeginCommandBuffer(command,&begin));
   vkCmdResetQueryPool(command,timestamps,0,2);
   VkMemoryBarrier visibility={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_HOST_WRITE_BIT,.dstAccessMask=VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT};
   vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,1,&visibility,0,NULL,0,NULL);
   vkCmdBindPipeline(command,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
   vkCmdBindDescriptorSets(command,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline_layout,0,1,&set,0,NULL);
   vkCmdPushConstants(command,pipeline_layout,VK_SHADER_STAGE_COMPUTE_BIT,0,sizeof(dimensions),dimensions);
   vkCmdWriteTimestamp(command,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,timestamps,0);
   for(uint32_t i=0;i<iterations;i++) {
      vkCmdDispatch(command,groups,1,1);
      if(i+1<iterations) {
         VkMemoryBarrier order={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT,.dstAccessMask=VK_ACCESS_SHADER_WRITE_BIT};
         vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,1,&order,0,NULL,0,NULL);
      }
   }
   vkCmdWriteTimestamp(command,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,timestamps,1);
   visibility.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT;visibility.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
   vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&visibility,0,NULL,0,NULL);
   VK_CHECK(vkEndCommandBuffer(command));
   VkFenceCreateInfo fence_info={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
   VK_CHECK(vkCreateFence(device,&fence_info,NULL,&fence));
   VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&command};
   const uint64_t host_start=monotonic_ns();
   if(!host_start) goto cleanup;
   uncertain=true;
   VK_CHECK(vkQueueSubmit(queue,1,&submit,fence));
   VK_CHECK(vkWaitForFences(device,1,&fence,VK_TRUE,UINT64_C(120000000000)));
   uncertain=false;
   const uint64_t host_end=monotonic_ns();
   if(host_end<host_start) goto cleanup;
   uint64_t ticks[2];
   VK_CHECK(vkGetQueryPoolResults(device,timestamps,0,2,sizeof(ticks),ticks,sizeof(uint64_t),VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WAIT_BIT));
   uint64_t mask=valid_bits==64?UINT64_MAX:((UINT64_C(1)<<valid_bits)-1);
   uint64_t delta=(ticks[1]-ticks[0])&mask;
   const double gpu_ns=(double)delta*properties.limits.timestampPeriod;
   const double wrap_ns=((double)mask+1.0)*properties.limits.timestampPeriod;
   if(!delta || gpu_ns>120e9 || (double)(host_end-host_start)>=wrap_ns/2) {
      fprintf(stderr,"Timestamp interval is zero, out of budget, or ambiguous after wrap.\n");
      goto cleanup;
   }
   bool exact=memcmp(reference.data,buffers[2].mapped,reference.size)==0;
   printf("{\"schema\":\"ps5-corpus-run-v1\",\"iterations\":%u,\"GPU_ticks\":%" PRIu64 ",\"timestamp_valid_bits\":%u,\"timestamp_period_ns\":%.9g,\"GPU_batch_ns\":%.9g,\"host_submit_wait_ns\":%" PRIu64 ",\"reference_exact\":%s,\"persistent_pipeline_cache\":false}\n",iterations,delta,valid_bits,properties.limits.timestampPeriod,gpu_ns,host_end-host_start,exact?"true":"false");
   exit_code=exact?0:1;
cleanup:
   if(uncertain) {
      fprintf(stderr,"Ambiguous completion: retain all resources for ordinary OS title close.\n");
      return 1;
   }
   if(device) {
      if(fence) vkDestroyFence(device,fence,NULL);
      if(timestamps) vkDestroyQueryPool(device,timestamps,NULL);
      if(commands) vkDestroyCommandPool(device,commands,NULL);
      if(pipeline) vkDestroyPipeline(device,pipeline,NULL);
      if(pipeline_layout) vkDestroyPipelineLayout(device,pipeline_layout,NULL);
      if(descriptors) vkDestroyDescriptorPool(device,descriptors,NULL);
      if(layout) vkDestroyDescriptorSetLayout(device,layout,NULL);
      if(module) vkDestroyShaderModule(device,module,NULL);
      for(unsigned i=0;i<3;i++) {
         if(buffers[i].mapped) vkUnmapMemory(device,buffers[i].memory);
         if(buffers[i].buffer) vkDestroyBuffer(device,buffers[i].buffer,NULL);
         if(buffers[i].memory) vkFreeMemory(device,buffers[i].memory,NULL);
      }
      vkDestroyDevice(device,NULL);
   }
   if(instance) vkDestroyInstance(instance,NULL);
   free(shader.data); free(input[0].data); free(input[1].data); free(reference.data);
   return exit_code;
}
