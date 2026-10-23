/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include "amd_family.h"
#include "vulkan/vulkan.h"
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); abort(); } } while (0)
#define RADV_SUBGROUP_SIZE 64

/* These reduced records and the LDS/chain adapters are CPU test plumbing.
 * Policy definitions themselves are extracted verbatim from the source pin.
 * This checks decisions, not the platform ABI or physical topology. */
struct radv_shader_info { bool is_ngg; unsigned lds_size, num_tess_patches; };
static unsigned radv_calculate_lds_size(const struct radv_shader_info *info, enum amd_gfx_level level)
{ (void)level; return info->lds_size; }
static uint32_t get_required_subgroup_size(const void *chain)
{
   const VkBaseInStructure *base = chain;
   while (base) {
      if (base->sType == VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_REQUIRED_SUBGROUP_SIZE_CREATE_INFO)
         return ((const VkPipelineShaderStageRequiredSubgroupSizeCreateInfo *)base)->requiredSubgroupSize;
      base = base->pNext;
   }
   return 0;
}
void vk_set_subgroup_size(nir_shader *, uint32_t, uint32_t, uint32_t, uint32_t, const void *, bool, bool);
#include "policy.h"

int main(void)
{
   glsl_type_singleton_init_or_ref();
   unsigned cases = 0;
   for (unsigned local = 16; local <= 128; local *= 2)
      for (unsigned preferred = 32; preferred <= 64; preferred *= 2)
         for (unsigned required = 0; required <= 2; required++) {
            nir_shader_compiler_options options = {0};
            nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &options, "wave policy");
            b.shader->info.workgroup_size[0] = local;
            b.shader->info.workgroup_size[1] = b.shader->info.workgroup_size[2] = 1;
            VkPipelineShaderStageRequiredSubgroupSizeCreateInfo rss = {
               .sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_REQUIRED_SUBGROUP_SIZE_CREATE_INFO,
               .requiredSubgroupSize = required * 32};
            vk_set_subgroup_size(b.shader, preferred, 32, 64, 0x10600,
                                 required ? &rss : NULL, true, false);
            CHECK(b.shader->info.min_subgroup_size == (required ? required * 32 : 32));
            CHECK(b.shader->info.max_subgroup_size == (required ? required * 32 : 64));
            if (required) CHECK(b.shader->info.api_subgroup_size == required * 32);
            ralloc_free(b.shader);
            cases++;
         }
   struct radv_shader_info shader = {.num_tess_patches = 1};
   CHECK(radv_should_use_wgp_mode(GFX10_3, MESA_SHADER_COMPUTE, &shader)); cases++;
   shader.lds_size = 256;
   CHECK(!radv_should_use_wgp_mode(GFX10_3, MESA_SHADER_COMPUTE, &shader)); cases++;
   shader.lds_size = 0;
   CHECK(!radv_should_use_wgp_mode(GFX10_3, MESA_SHADER_FRAGMENT, &shader)); cases++;
   shader.is_ngg = true;
   CHECK(!radv_should_use_wgp_mode(GFX10_3, MESA_SHADER_GEOMETRY, &shader)); cases++;
   shader.is_ngg = false; shader.num_tess_patches = 0;
   CHECK(!radv_should_use_wgp_mode(GFX10_3, MESA_SHADER_TESS_CTRL, &shader)); cases++;
   CHECK(!radv_should_use_wgp_mode(GFX9, MESA_SHADER_COMPUTE, &shader)); cases++;
   printf("{\"source_policy_cases\":%u,\"native_execution\":false}\n", cases);
   glsl_type_singleton_decref();
}
