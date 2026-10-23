/* SPDX-License-Identifier: MIT
 * Native-link entry for the unchanged standalone corpus. No loader or GPU
 * implementation is provided here: resolve the archive's public ICD interface.
 */
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>
#include <math.h>

#if defined(__PROSPERO__) && defined(__clang__)
/* The pinned public SDK's qualified _Generic associations diagnose at the
 * macro use under strict C11. Clang's type-generic intrinsic keeps the standard
 * finite classification and single evaluation without changing SDK headers. */
#undef isfinite
#define isfinite(value) __builtin_isfinite(value)
#endif

VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vk_icdGetInstanceProcAddr(VkInstance, const char *);

#define INSTANCE_FUNCTIONS(X) \
   X(DestroyInstance) X(EnumeratePhysicalDevices) X(GetPhysicalDeviceProperties) \
   X(GetPhysicalDeviceMemoryProperties) X(GetPhysicalDeviceFeatures2) \
   X(GetPhysicalDeviceQueueFamilyProperties) X(CreateDevice) X(GetDeviceProcAddr)
#define DEVICE_FUNCTIONS(X) \
   X(DestroyDevice) X(GetDeviceQueue) X(CreateBuffer) X(DestroyBuffer) \
   X(GetBufferMemoryRequirements) X(AllocateMemory) X(FreeMemory) X(BindBufferMemory) \
   X(MapMemory) X(UnmapMemory) X(CreateShaderModule) X(DestroyShaderModule) \
   X(CreateDescriptorSetLayout) X(DestroyDescriptorSetLayout) \
   X(CreatePipelineLayout) X(DestroyPipelineLayout) X(CreateComputePipelines) \
   X(DestroyPipeline) X(CreateDescriptorPool) X(DestroyDescriptorPool) \
   X(AllocateDescriptorSets) X(UpdateDescriptorSets) X(CreateCommandPool) \
   X(DestroyCommandPool) X(AllocateCommandBuffers) X(BeginCommandBuffer) \
   X(EndCommandBuffer) X(CmdBindPipeline) X(CmdBindDescriptorSets) \
   X(CmdPushConstants) X(CmdDispatch) X(CmdPipelineBarrier) X(CreateFence) \
   X(DestroyFence) X(QueueSubmit) X(WaitForFences) X(CreateQueryPool) \
   X(DestroyQueryPool) X(CmdResetQueryPool) X(CmdWriteTimestamp) X(GetQueryPoolResults)
#define DECLARE(name) static PFN_vk##name vk##name;
INSTANCE_FUNCTIONS(DECLARE)
DEVICE_FUNCTIONS(DECLARE)
#undef DECLARE

static VkResult VKAPI_CALL
standalone_create_instance(const VkInstanceCreateInfo *info,
                           const VkAllocationCallbacks *allocator, VkInstance *instance)
{
   PFN_vkCreateInstance create = (PFN_vkCreateInstance)
      vk_icdGetInstanceProcAddr(VK_NULL_HANDLE, "vkCreateInstance");
   if (!create)
      return VK_ERROR_INITIALIZATION_FAILED;
   VkResult result = create(info, allocator, instance);
   if (result != VK_SUCCESS)
      return result;
#define LOAD(name) vk##name = (PFN_vk##name)vk_icdGetInstanceProcAddr(*instance, "vk" #name);
   INSTANCE_FUNCTIONS(LOAD)
#undef LOAD
#define CHECK(name) if (!vk##name) return VK_ERROR_INITIALIZATION_FAILED;
   INSTANCE_FUNCTIONS(CHECK)
#undef CHECK
   return VK_SUCCESS;
}

static VkResult VKAPI_CALL
standalone_create_device(VkPhysicalDevice physical, const VkDeviceCreateInfo *info,
                         const VkAllocationCallbacks *allocator, VkDevice *device)
{
   VkResult result = vkCreateDevice(physical, info, allocator, device);
   if (result != VK_SUCCESS)
      return result;
#define LOAD(name) vk##name = (PFN_vk##name)vkGetDeviceProcAddr(*device, "vk" #name);
   DEVICE_FUNCTIONS(LOAD)
#undef LOAD
#define CHECK(name) if (!vk##name) goto unavailable;
   DEVICE_FUNCTIONS(CHECK)
#undef CHECK
   return VK_SUCCESS;
unavailable:
   /* No submission has occurred. A missing destroy entry retains the object
    * for ordinary OS close; never call an unavailable function pointer. */
   if (vkDestroyDevice)
      vkDestroyDevice(*device, allocator);
   *device = VK_NULL_HANDLE;
   return VK_ERROR_INITIALIZATION_FAILED;
}

#define vkCreateInstance standalone_create_instance
#define vkCreateDevice standalone_create_device
#include "corpus_runner.c"
