/* SPDX-License-Identifier: GPL-3.0-or-later
 * Derived from the local GPL-3.0-or-later PS5 AI GPU probe.
 * A bounded driver microbenchmark; no model, image engine or LLM dependency.
 * Native PS5 title entry, linked statically against PS5 RADV without a loader.
 */
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/stat.h>
#include <unistd.h>
#include <pthread.h>
#include <stdatomic.h>
#include <math.h>
#include "probe_spv.h"
#include "bench_config.h"

VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vk_icdGetInstanceProcAddr(VkInstance, const char *);
#if defined(__PROSPERO__)
int sceKernelDebugOutText(int, const char *);
int ps5_klog_capture_stderr(const char *);
size_t sceKernelGetDirectMemorySize(void);
int sceKernelAvailableDirectMemorySize(off_t, off_t, size_t, off_t *, size_t *);
#endif

#define INSTANCE_FUNCTIONS(X) \
    X(DestroyInstance) X(EnumeratePhysicalDevices) X(GetPhysicalDeviceProperties) \
    X(GetPhysicalDeviceMemoryProperties) X(GetPhysicalDeviceFeatures) \
    X(GetPhysicalDeviceQueueFamilyProperties) X(EnumerateDeviceExtensionProperties) \
    X(GetPhysicalDeviceMemoryProperties2) X(GetPhysicalDeviceFeatures2) X(CreateDevice) X(GetDeviceProcAddr)
#define DEVICE_FUNCTIONS(X) \
    X(DestroyDevice) X(GetDeviceQueue) X(CreateBuffer) X(DestroyBuffer) \
    X(GetBufferMemoryRequirements) X(AllocateMemory) X(FreeMemory) \
    X(BindBufferMemory) X(MapMemory) X(UnmapMemory) \
    X(FlushMappedMemoryRanges) X(InvalidateMappedMemoryRanges) \
    X(CreateShaderModule) X(DestroyShaderModule) X(CreateDescriptorSetLayout) \
    X(DestroyDescriptorSetLayout) X(CreatePipelineLayout) X(DestroyPipelineLayout) \
    X(CreateComputePipelines) X(DestroyPipeline) X(CreateDescriptorPool) \
    X(DestroyDescriptorPool) X(AllocateDescriptorSets) X(UpdateDescriptorSets) \
    X(CreateCommandPool) X(DestroyCommandPool) X(AllocateCommandBuffers) \
    X(BeginCommandBuffer) X(EndCommandBuffer) X(CmdBindPipeline) \
    X(CmdBindDescriptorSets) X(CmdPushConstants) X(CmdDispatch) X(CmdPipelineBarrier) \
    X(CreateFence) X(DestroyFence) X(ResetFences) X(GetFenceStatus) X(QueueSubmit) X(WaitForFences) \
    X(ResetCommandPool) X(CreateQueryPool) X(DestroyQueryPool) X(CmdResetQueryPool) \
    X(CmdWriteTimestamp) X(GetQueryPoolResults) X(CmdCopyBuffer)
#define DECLARE(name) static PFN_vk##name vk##name;
INSTANCE_FUNCTIONS(DECLARE)
DEVICE_FUNCTIONS(DECLARE)
#undef DECLARE

static FILE *log_file;
static bool log_healthy = true;
static int failures;
static bool gpu_work_may_be_pending;

static void report(const char *fmt, ...) {
    char line[1024];
    va_list args;
    va_start(args, fmt);
    vsnprintf(line, sizeof(line), fmt, args);
    va_end(args);
    fprintf(stderr, "[ai-gpu-probe] %s\n", line);
    fflush(stderr);
    if (log_file) {
        if (fprintf(log_file, "%s\n", line) < 0 || fflush(log_file) || fsync(fileno(log_file))) {
            log_healthy = false;
            fprintf(stderr, "[ai-gpu-probe] persistent_log_write_failed errno=%d\n", errno);
            fflush(stderr);
        }
    }
#if defined(__PROSPERO__)
    char klog[1100];
    snprintf(klog, sizeof(klog), "[ai-gpu-probe] %s\n", line);
    sceKernelDebugOutText(0, klog);
#endif
}

static bool result_ok(VkResult value, const char *operation) {
    report("%s result=%d %s", value == VK_SUCCESS ? "PASS" : "FAIL", value, operation);
    if (value != VK_SUCCESS || !log_healthy) failures++;
    return value == VK_SUCCESS && log_healthy;
}
#define REQUIRE(call) do { if (!log_healthy) { failures++; goto cleanup; } if (!result_ok((call), #call)) goto cleanup; } while (0)

static double now_ms(void) {
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now)) return 0;
    return now.tv_sec * 1000.0 + now.tv_nsec / 1e6;
}

static uint64_t clock_ns(clockid_t id) {
    struct timespec value;
    if (clock_gettime(id, &value)) return 0;
    return (uint64_t)value.tv_sec * UINT64_C(1000000000) + value.tv_nsec;
}

static void inventory_memory(VkPhysicalDevice physical, VkPhysicalDeviceMemoryProperties *memory) {
    vkGetPhysicalDeviceMemoryProperties(physical, memory);
    for (uint32_t i = 0; i < memory->memoryHeapCount; i++)
        report("heap=%u bytes=%llu flags=0x%x", i,
               (unsigned long long)memory->memoryHeaps[i].size, memory->memoryHeaps[i].flags);
    for (uint32_t i = 0; i < memory->memoryTypeCount; i++)
        report("memory_type=%u heap=%u flags=0x%x", i,
               memory->memoryTypes[i].heapIndex, memory->memoryTypes[i].propertyFlags);
    VkPhysicalDeviceMemoryBudgetPropertiesEXT budget = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MEMORY_BUDGET_PROPERTIES_EXT };
    VkPhysicalDeviceMemoryProperties2 properties = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MEMORY_PROPERTIES_2, .pNext = &budget };
    uint32_t count = 0;
    if (vkEnumerateDeviceExtensionProperties(physical, NULL, &count, NULL) != VK_SUCCESS || count > 2048)
        return;
    VkExtensionProperties *extensions = calloc(count ? count : 1, sizeof(*extensions));
    if (!extensions) return;
    bool supported = false;
    if (vkEnumerateDeviceExtensionProperties(physical, NULL, &count, extensions) == VK_SUCCESS) {
        for (uint32_t i = 0; i < count; i++) {
            if (!strcmp(extensions[i].extensionName, VK_EXT_MEMORY_BUDGET_EXTENSION_NAME)) supported = true;
            if (strstr(extensions[i].extensionName, "16bit") || strstr(extensions[i].extensionName, "float16") ||
                strstr(extensions[i].extensionName, "memory_budget")) report("extension=%s", extensions[i].extensionName);
        }
    }
    free(extensions);
    if (supported && vkGetPhysicalDeviceMemoryProperties2) {
        vkGetPhysicalDeviceMemoryProperties2(physical, &properties);
        for (uint32_t i = 0; i < properties.memoryProperties.memoryHeapCount; i++)
            report("heap=%u budget_bytes=%llu usage_bytes=%llu", i,
                   (unsigned long long)budget.heapBudget[i], (unsigned long long)budget.heapUsage[i]);
    } else report("memory_budget=unavailable (heap size alone is not free memory)");
}

#ifndef BENCH_QUALIFICATION_BODY
#define BENCH_QUALIFICATION_BODY "qualification.inc"
#endif
#include BENCH_QUALIFICATION_BODY

static void run_probe(void) {
#ifdef BENCH_DISABLE_SHADER_CACHE
    if (setenv("MESA_SHADER_CACHE_DISABLE", "true", 1)) {
        report("FAIL cannot isolate experimental shader cache"); failures++; return;
    }
#endif
    enum { WORDS = 1048576, WARMUP = 6, SAMPLES = 31 };
    const VkDeviceSize bytes = WORDS * sizeof(uint32_t);
    VkInstance instance = VK_NULL_HANDLE;
    VkDevice device = VK_NULL_HANDLE;
    VkPhysicalDevice physical = VK_NULL_HANDLE;
    VkQueue queue = VK_NULL_HANDLE;
    VkQueue queue2 = VK_NULL_HANDLE;
    VkBuffer buffer = VK_NULL_HANDLE;
    VkDeviceMemory memory = VK_NULL_HANDLE;
    VkShaderModule shader = VK_NULL_HANDLE;
    VkDescriptorSetLayout descriptor_layout = VK_NULL_HANDLE;
    VkPipelineLayout pipeline_layout = VK_NULL_HANDLE;
    VkPipeline pipeline = VK_NULL_HANDLE;
    VkDescriptorPool descriptor_pool = VK_NULL_HANDLE;
    VkCommandPool command_pool = VK_NULL_HANDLE;
    VkFence fence = VK_NULL_HANDLE;
    VkQueryPool queries = VK_NULL_HANDLE;
    uint32_t *mapped = NULL;
    bool coherent = false;
    PFN_vkCreateInstance create_instance = (PFN_vkCreateInstance)vk_icdGetInstanceProcAddr(NULL, "vkCreateInstance");
    if (!create_instance) { report("FAIL missing vkCreateInstance"); failures++; return; }
    VkApplicationInfo app = { .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
        .pApplicationName = "PS5 AI GPU qualification", .apiVersion = VK_API_VERSION_1_2 };
    VkInstanceCreateInfo instance_info = { .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app };
    REQUIRE(create_instance(&instance_info, NULL, &instance));
#define LOAD_INSTANCE(name) do { \
    vk##name = (PFN_vk##name)vk_icdGetInstanceProcAddr(instance, "vk" #name); \
    if (!vk##name) { report("FAIL missing vk" #name); failures++; goto cleanup; } \
} while (0);
    INSTANCE_FUNCTIONS(LOAD_INSTANCE)
#undef LOAD_INSTANCE
    uint32_t physical_count = 1;
    VkResult enumerate_result = vkEnumeratePhysicalDevices(instance, &physical_count, &physical);
    if ((enumerate_result != VK_SUCCESS && enumerate_result != VK_INCOMPLETE) || !physical_count) {
        report("FAIL enumerate devices result=%d count=%u", enumerate_result, physical_count); failures++; goto cleanup;
    }
    VkPhysicalDeviceProperties properties;
    VkPhysicalDeviceMemoryProperties memory_properties;
    VkPhysicalDeviceFeatures features;
    vkGetPhysicalDeviceProperties(physical, &properties);
    vkGetPhysicalDeviceFeatures(physical, &features);
    VkPhysicalDeviceShaderFloat16Int8Features narrow = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_FLOAT16_INT8_FEATURES };
    VkPhysicalDeviceFeatures2 features2 = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, .pNext = &narrow };
    vkGetPhysicalDeviceFeatures2(physical, &features2);
    report("narrow_features shaderFloat16=%u shaderInt8=%u", narrow.shaderFloat16, narrow.shaderInt8);
    report("device=%s vendor=0x%x device_id=0x%x type=%u api=%u.%u.%u driver=%u", properties.deviceName,
           properties.vendorID, properties.deviceID, properties.deviceType,
           VK_VERSION_MAJOR(properties.apiVersion), VK_VERSION_MINOR(properties.apiVersion),
           VK_VERSION_PATCH(properties.apiVersion), properties.driverVersion);
    report("limits maxStorageBufferRange=%u maxMemoryAllocationCount=%u nonCoherentAtomSize=%llu shaderInt16=%u",
           properties.limits.maxStorageBufferRange, properties.limits.maxMemoryAllocationCount,
           (unsigned long long)properties.limits.nonCoherentAtomSize, features.shaderInt16);
    inventory_memory(physical, &memory_properties);
    if (properties.vendorID != 0x1002 || properties.deviceType == VK_PHYSICAL_DEVICE_TYPE_CPU) {
        report("FAIL selected device is not an AMD hardware GPU"); failures++; goto cleanup;
    }
    uint32_t family_count = 0, family = UINT32_MAX;
    vkGetPhysicalDeviceQueueFamilyProperties(physical, &family_count, NULL);
    if (!family_count || family_count > 64) { report("FAIL invalid queue count=%u", family_count); failures++; goto cleanup; }
    VkQueueFamilyProperties families[64];
    vkGetPhysicalDeviceQueueFamilyProperties(physical, &family_count, families);
    for (uint32_t i = 0; i < family_count; i++) {
        report("queue_family=%u count=%u flags=0x%x", i, families[i].queueCount, families[i].queueFlags);
        if (family == UINT32_MAX && families[i].queueCount && (families[i].queueFlags & VK_QUEUE_COMPUTE_BIT)) family = i;
    }
    for (uint32_t i = 0; i < family_count; i++)
        if (families[i].queueCount >= 2 && (families[i].queueFlags & VK_QUEUE_COMPUTE_BIT)) { family = i; break; }
    if (family == UINT32_MAX) { report("FAIL no compute queue"); failures++; goto cleanup; }
    float priority[2] = {0.5f, 0.5f};
    uint32_t queue_count = families[family].queueCount >= 2 ? 2 : 1;
    VkDeviceQueueCreateInfo queue_info = { .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
        .queueFamilyIndex = family, .queueCount = queue_count, .pQueuePriorities = priority };
    VkDeviceCreateInfo device_info = { .sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
        .pNext = &narrow, .queueCreateInfoCount = 1, .pQueueCreateInfos = &queue_info };
#ifdef BENCH_DEVICE_SETUP
    if (!BENCH_DEVICE_SETUP(instance, physical, &device_info, &narrow)) { failures++; goto cleanup; }
#endif
    REQUIRE(vkCreateDevice(physical, &device_info, NULL, &device));
#define LOAD_DEVICE(name) do { \
    vk##name = (PFN_vk##name)vkGetDeviceProcAddr(device, "vk" #name); \
    if (!vk##name) { report("FAIL missing vk" #name); failures++; goto cleanup; } \
} while (0);
    DEVICE_FUNCTIONS(LOAD_DEVICE)
#undef LOAD_DEVICE
    vkGetDeviceQueue(device, family, 0, &queue);
    if (queue_count == 2) vkGetDeviceQueue(device, family, 1, &queue2);
    VkBufferCreateInfo buffer_info = { .sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
        .size = bytes, .usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT, .sharingMode = VK_SHARING_MODE_EXCLUSIVE };
    REQUIRE(vkCreateBuffer(device, &buffer_info, NULL, &buffer));
    VkMemoryRequirements requirements;
    vkGetBufferMemoryRequirements(device, buffer, &requirements);
    uint32_t memory_type = UINT32_MAX;
    for (uint32_t i = 0; i < memory_properties.memoryTypeCount; i++) {
        if ((requirements.memoryTypeBits & (1u << i)) &&
            (memory_properties.memoryTypes[i].propertyFlags & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)) {
            memory_type = i;
            if (memory_properties.memoryTypes[i].propertyFlags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT) break;
        }
    }
    if (memory_type == UINT32_MAX) { report("FAIL no host-visible storage memory"); failures++; goto cleanup; }
    coherent = (memory_properties.memoryTypes[memory_type].propertyFlags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT) != 0;
    VkMemoryAllocateInfo allocation = { .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
        .allocationSize = requirements.size, .memoryTypeIndex = memory_type };
    report("allocation requested=%llu actual=%llu type=%u coherent=%u", (unsigned long long)bytes,
           (unsigned long long)requirements.size, memory_type, coherent);
    REQUIRE(vkAllocateMemory(device, &allocation, NULL, &memory));
    REQUIRE(vkBindBufferMemory(device, buffer, memory, 0));
    REQUIRE(vkMapMemory(device, memory, 0, VK_WHOLE_SIZE, 0, (void **)&mapped));
    VkShaderModuleCreateInfo shader_info = { .sType = VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
        .codeSize = sizeof(probe_spv), .pCode = probe_spv };
    REQUIRE(vkCreateShaderModule(device, &shader_info, NULL, &shader));
    VkDescriptorSetLayoutBinding binding = { .binding = 0, .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
        .descriptorCount = 1, .stageFlags = VK_SHADER_STAGE_COMPUTE_BIT };
    VkDescriptorSetLayoutCreateInfo descriptor_info = { .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,
        .bindingCount = 1, .pBindings = &binding };
    REQUIRE(vkCreateDescriptorSetLayout(device, &descriptor_info, NULL, &descriptor_layout));
    VkPushConstantRange push_range = { .stageFlags = VK_SHADER_STAGE_COMPUTE_BIT, .size = 8 };
    VkPipelineLayoutCreateInfo layout_info = { .sType = VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
        .setLayoutCount = 1, .pSetLayouts = &descriptor_layout, .pushConstantRangeCount = 1, .pPushConstantRanges = &push_range };
    REQUIRE(vkCreatePipelineLayout(device, &layout_info, NULL, &pipeline_layout));
    VkComputePipelineCreateInfo pipeline_info = { .sType = VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,
        .stage = { .sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = VK_SHADER_STAGE_COMPUTE_BIT,
            .module = shader, .pName = "main" }, .layout = pipeline_layout };
    double pipeline_start = now_ms();
    REQUIRE(vkCreateComputePipelines(device, VK_NULL_HANDLE, 1, &pipeline_info, NULL, &pipeline));
    report("pipeline_compile_ms=%.3f", now_ms() - pipeline_start);
    VkDescriptorPoolSize pool_size = { .type = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .descriptorCount = 1 };
    VkDescriptorPoolCreateInfo descriptor_pool_info = { .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,
        .maxSets = 1, .poolSizeCount = 1, .pPoolSizes = &pool_size };
    REQUIRE(vkCreateDescriptorPool(device, &descriptor_pool_info, NULL, &descriptor_pool));
    VkDescriptorSet descriptor_set;
    VkDescriptorSetAllocateInfo descriptor_allocate = { .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
        .descriptorPool = descriptor_pool, .descriptorSetCount = 1, .pSetLayouts = &descriptor_layout };
    REQUIRE(vkAllocateDescriptorSets(device, &descriptor_allocate, &descriptor_set));
    VkDescriptorBufferInfo descriptor_buffer = { .buffer = buffer, .range = bytes };
    VkWriteDescriptorSet write = { .sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,
        .dstSet = descriptor_set, .dstBinding = 0, .descriptorCount = 1,
        .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .pBufferInfo = &descriptor_buffer };
    vkUpdateDescriptorSets(device, 1, &write, 0, NULL);
    VkCommandPoolCreateInfo command_pool_info = { .sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO, .queueFamilyIndex = family };
    REQUIRE(vkCreateCommandPool(device, &command_pool_info, NULL, &command_pool));
    VkQueryPoolCreateInfo query_info = { .sType = VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,
        .queryType = VK_QUERY_TYPE_TIMESTAMP, .queryCount = 2 };
    bool timestamps = families[family].timestampValidBits > 0 && properties.limits.timestampPeriod > 0;
    if (timestamps) REQUIRE(vkCreateQueryPool(device, &query_info, NULL, &queries));
    report("timing timestamp_valid_bits=%u timestamp_period_ns=%.9g GPU_timestamp_accuracy=unverified no_logging_inside_CPU_interval=1",
           families[family].timestampValidBits, (double)properties.limits.timestampPeriod);
    VkFenceCreateInfo fence_info = { .sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO };
    REQUIRE(vkCreateFence(device, &fence_info, NULL, &fence));
    for (uint32_t test = 0; test < 3; test++) {
      const uint32_t words = test == 2 ? WORDS : 4096, dispatches = test == 1 ? 32 : 1;
      for (uint32_t round = 0; round < WARMUP + SAMPLES; round++) {
        for (uint32_t i = 0; i < words; i++) mapped[i] = i ^ (round * 7919u);
        VkMappedMemoryRange range = { .sType = VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE, .memory = memory, .size = VK_WHOLE_SIZE };
        if (!coherent) REQUIRE(vkFlushMappedMemoryRanges(device, 1, &range));
        REQUIRE(vkResetCommandPool(device, command_pool, 0));
        REQUIRE(vkResetFences(device, 1, &fence));
        VkCommandBuffer command;
        VkCommandBufferAllocateInfo command_allocate = { .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
            .commandPool = command_pool, .level = VK_COMMAND_BUFFER_LEVEL_PRIMARY, .commandBufferCount = 1 };
        REQUIRE(vkAllocateCommandBuffers(device, &command_allocate, &command));
        VkCommandBufferBeginInfo begin = { .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO, .flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT };
        REQUIRE(vkBeginCommandBuffer(command, &begin));
        if (timestamps) {
            vkCmdResetQueryPool(command, queries, 0, 2);
            vkCmdWriteTimestamp(command, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, queries, 0);
        }
        VkMemoryBarrier host_to_compute = { .sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
            .srcAccessMask = VK_ACCESS_HOST_WRITE_BIT, .dstAccessMask = VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_SHADER_WRITE_BIT };
        vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_HOST_BIT, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, 0, 1, &host_to_compute, 0, NULL, 0, NULL);
        uint32_t parameters[2] = { 3u, 7u };
        vkCmdBindPipeline(command, VK_PIPELINE_BIND_POINT_COMPUTE, pipeline);
        vkCmdBindDescriptorSets(command, VK_PIPELINE_BIND_POINT_COMPUTE, pipeline_layout, 0, 1, &descriptor_set, 0, NULL);
        vkCmdPushConstants(command, pipeline_layout, VK_SHADER_STAGE_COMPUTE_BIT, 0, sizeof(parameters), parameters);
        for (uint32_t dispatch = 0; dispatch < dispatches; dispatch++) {
            if (dispatch) {
                VkMemoryBarrier dependency = { .sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
                    .srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT,
                    .dstAccessMask = VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_SHADER_WRITE_BIT };
                vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,
                    VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, 0, 1, &dependency, 0, NULL, 0, NULL);
            }
            vkCmdDispatch(command, words / 64, 1, 1);
        }
        VkMemoryBarrier compute_to_host = { .sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
            .srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT, .dstAccessMask = VK_ACCESS_HOST_READ_BIT };
        vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_PIPELINE_STAGE_HOST_BIT, 0, 1, &compute_to_host, 0, NULL, 0, NULL);
        if (timestamps) vkCmdWriteTimestamp(command, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, queries, 1);
        REQUIRE(vkEndCommandBuffer(command));
        VkSubmitInfo submit = { .sType = VK_STRUCTURE_TYPE_SUBMIT_INFO, .commandBufferCount = 1, .pCommandBuffers = &command };
        /* No logging, allocation, query fetch or readback in this interval.
         * Even a failed submit may have touched GPU objects: retain until a
         * successful fence proves completion. Never retry a failed submit. */
        if (!log_healthy) { failures++; goto cleanup; }
        gpu_work_may_be_pending = true;
        const uint64_t thread_begin = clock_ns(CLOCK_THREAD_CPUTIME_ID);
        const uint64_t start = clock_ns(CLOCK_MONOTONIC);
        VkResult submitted = vkQueueSubmit(queue, 1, &submit, fence);
        const uint64_t after_submit = clock_ns(CLOCK_MONOTONIC);
        VkResult waited = submitted == VK_SUCCESS ? vkWaitForFences(device, 1, &fence, VK_TRUE, UINT64_C(10000000000)) : VK_NOT_READY;
        const uint64_t end = clock_ns(CLOCK_MONOTONIC);
        const uint64_t thread_end = clock_ns(CLOCK_THREAD_CPUTIME_ID);
        if (!result_ok(submitted, "vkQueueSubmit") || !result_ok(waited, "vkWaitForFences")) goto cleanup;
        gpu_work_may_be_pending = false;
        if (!start || after_submit < start || end < after_submit) { failures++; goto cleanup; }
        uint64_t ticks[2] = {0};
        uint64_t gpu_ns = 0;
        if (timestamps) {
            REQUIRE(vkGetQueryPoolResults(device, queries, 0, 2, sizeof(ticks), ticks, sizeof(uint64_t), VK_QUERY_RESULT_64_BIT));
            const uint32_t bits = families[family].timestampValidBits;
            const uint64_t mask = bits >= 64 ? UINT64_MAX : (UINT64_C(1) << bits) - 1;
            gpu_ns = (uint64_t)(((ticks[1] - ticks[0]) & mask) * (double)properties.limits.timestampPeriod);
        }
        if (!coherent) REQUIRE(vkInvalidateMappedMemoryRanges(device, 1, &range));
        uint32_t mismatches = 0;
        uint64_t checksum = 0;
        for (uint32_t i = 0; i < words; i++) {
            uint32_t expected = i ^ (round * 7919u);
            for (uint32_t d = 0; d < dispatches; d++) expected = expected * parameters[0] + parameters[1];
            if (mapped[i] != expected) {
                if (mismatches < 8) report("mismatch round=%u i=%u gpu=%u expected=%u", round, i, mapped[i], expected);
                mismatches++;
            }
            checksum += mapped[i];
        }
        report("SAMPLE case=%u phase=%s index=%u words=%u dispatches=%u submit_ns=%llu wait_ns=%llu wall_ns=%llu thread_cpu_ns=%llu gpu_ns=%llu timestamp_available=%u mismatches=%u checksum=%llu",
               test, round < WARMUP ? "warmup" : "warm", round, words, dispatches,
               (unsigned long long)(after_submit-start), (unsigned long long)(end-after_submit),
               (unsigned long long)(end-start), (unsigned long long)(thread_begin && thread_end >= thread_begin ? thread_end-thread_begin : 0),
               (unsigned long long)gpu_ns, timestamps, mismatches, (unsigned long long)checksum);
        if (mismatches) failures++;
        if (mismatches) goto cleanup;
      }
    }
    /* Measure repeated queries of a fence whose completion and exact readback
     * were already established. This targets idle-marker polling separately
     * from dispatch latency; it does not submit any additional GPU work. */
    for (uint32_t round=0; round<WARMUP+SAMPLES; round++) {
        VkResult status=VK_SUCCESS;
        const uint32_t count=10000;
        const uint64_t start=clock_ns(CLOCK_MONOTONIC);
        for (uint32_t i=0; i<count; i++) {
            status=vkGetFenceStatus(device, fence);
            if (status != VK_SUCCESS) break;
        }
        const uint64_t end=clock_ns(CLOCK_MONOTONIC);
        if (!result_ok(status, "vkGetFenceStatus(signaled)") || !start || end<start) goto cleanup;
        report("FENCE_POLL phase=%s index=%u queries=%u wall_ns=%llu result=%d",
               round<WARMUP ? "warmup" : "warm", round, count,
               (unsigned long long)(end-start), status);
    }
    run_qualification(physical, device, queue, queue2, family, memory_type, coherent,
                      &properties, families[family].timestampValidBits, pipeline,
                      pipeline_layout, descriptor_layout, narrow.shaderFloat16);
    inventory_memory(physical, &memory_properties);
cleanup:
    if (gpu_work_may_be_pending) {
        report("cleanup=skipped submission_or_fence_outcome_uncertain; close title before restarting; no unsafe buffer free");
        return;
    }
    if (fence && vkDestroyFence) vkDestroyFence(device, fence, NULL);
    if (queries && vkDestroyQueryPool) vkDestroyQueryPool(device, queries, NULL);
    if (command_pool && vkDestroyCommandPool) vkDestroyCommandPool(device, command_pool, NULL);
    if (descriptor_pool && vkDestroyDescriptorPool) vkDestroyDescriptorPool(device, descriptor_pool, NULL);
    if (pipeline && vkDestroyPipeline) vkDestroyPipeline(device, pipeline, NULL);
    if (pipeline_layout && vkDestroyPipelineLayout) vkDestroyPipelineLayout(device, pipeline_layout, NULL);
    if (descriptor_layout && vkDestroyDescriptorSetLayout) vkDestroyDescriptorSetLayout(device, descriptor_layout, NULL);
    if (shader && vkDestroyShaderModule) vkDestroyShaderModule(device, shader, NULL);
    if (mapped && vkUnmapMemory) vkUnmapMemory(device, memory);
    if (buffer && vkDestroyBuffer) vkDestroyBuffer(device, buffer, NULL);
    if (memory && vkFreeMemory) vkFreeMemory(device, memory, NULL);
    if (device && vkDestroyDevice) vkDestroyDevice(device, NULL);
    if (instance && vkDestroyInstance) vkDestroyInstance(instance, NULL);
}

int main(void) {
    char dynamic_log[256], dynamic_go[256];
    snprintf(dynamic_log, sizeof(dynamic_log), "%s-%d.log", BENCH_LOG_PATH, getpid());
    snprintf(dynamic_go, sizeof(dynamic_go), "%s-%d.go", BENCH_GO_PATH, getpid());
    mkdir("/data/ai", 0777);
    mkdir("/data/ai/logs", 0777);
    int log_fd = open(dynamic_log, O_WRONLY | O_CREAT | O_EXCL, 0644);
    log_file = log_fd < 0 ? NULL : fdopen(log_fd, "w");
    if (log_fd >= 0 && !log_file) close(log_fd);
    int data_errno = log_file ? 0 : errno, fallback_errno = 0;
    const char *log_path = dynamic_log;
    if (!log_file) {
        log_path = "/download0/vulkan-minimal.log";
        log_fd = open(log_path, O_WRONLY | O_CREAT | O_EXCL, 0644);
        log_file = log_fd < 0 ? NULL : fdopen(log_fd, "w");
        if (log_fd >= 0 && !log_file) close(log_fd);
        fallback_errno = log_file ? 0 : errno;
    }
    log_healthy = log_file != NULL;
#if defined(__PROSPERO__)
    ps5_klog_capture_stderr("[ai-gpu-probe:stderr]");
#endif
    report("log_path=%s open=%s data_errno=%d fallback_errno=%d", log_path, log_file ? "ok" : "failed", data_errno, fallback_errno);
    report("BEGIN pid=%d unix_time=%lld code=vulkan-qualification-v3 build=%s native_title=1 GPU_calls=0", (int)getpid(), (long long)time(NULL), BENCH_BUILD_ID);
    /* Host publishes this one-use PID permit only after normal launch and an
     * independent exact native owner observation. Waiting performs no GPU calls. */
    bool permit = false;
    char wanted[64]; snprintf(wanted, sizeof(wanted), "pid=%d\n", getpid());
    for (unsigned i=0; i<120 && log_healthy; i++) {
        FILE *go = fopen(dynamic_go, "r");
        if (go) {
            char body[64] = {0}; size_t n = fread(body, 1, sizeof(body)-1, go);
            permit = n == strlen(wanted) && !memcmp(body, wanted, n) && fgetc(go) == EOF;
            fclose(go); break;
        }
        sleep(1);
    }
    report("native_owner_permit=%u GPU_calls=0", permit);
    bool context_ready = true;
#if defined(__PROSPERO__)
    size_t direct_total = sceKernelGetDirectMemorySize(), direct_available = 0;
    off_t direct_start = -1;
    int direct_rc = sceKernelAvailableDirectMemorySize(0, (off_t)direct_total, 0x4000, &direct_start, &direct_available);
    report("native_context direct_total_bytes=%llu direct_available_rc=0x%08x direct_start=%lld direct_available_bytes=%llu query_only=1 gpu_init=0",
           (unsigned long long)direct_total, (unsigned)direct_rc, (long long)direct_start, (unsigned long long)direct_available);
    context_ready = direct_total > 0;
#endif
    if (!log_healthy || !context_ready || !permit) {
        failures++;
        report("FAIL GPU_skipped persistent_log_ready=%d direct_context_ready=%d", log_healthy, context_ready);
    } else run_probe();
    if (!log_healthy && !failures) failures++;
    report("END status=%s failures=%d", failures ? "failed" : "passed", failures);
    if (log_file) { fclose(log_file); log_file = NULL; }
#if defined(__PROSPERO__)
    /* PS5 native titles cannot call exit/_Exit safely. Close through the shell. */
    for (;;) sleep(1);
#else
    return failures ? 1 : 0;
#endif
}
