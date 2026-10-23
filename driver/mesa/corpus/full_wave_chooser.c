/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include "radv_shader.h"
#include "vk_util.h"
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); exit(1); } } while (0)
void vk_set_subgroup_size(nir_shader *, uint32_t, uint32_t, uint32_t, uint32_t, const void *, bool, bool);
/* The three definitions are verbatim pinned source. No chooser/gather adapter. */
#include "chooser.h"

static unsigned run(unsigned local, unsigned preferred, unsigned required,
                    bool varying, bool full, bool modern, bool implicit_off,
                    unsigned feature)
{
   nir_shader_compiler_options options = {0};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &options, "full chooser");
   b.shader->info.workgroup_size[0] = local;
   b.shader->info.workgroup_size[1] = b.shader->info.workgroup_size[2] = 1;
   if (feature == 1)
      nir_read_first_invocation(&b, nir_imm_int(&b, 42));
   b.shader->info.cs.has_cooperative_matrix = feature == 2;
   if (feature == 3) {
      nir_variable *query = nir_variable_create(b.shader, nir_var_shader_temp, glsl_uint_type(), "query metadata");
      query->data.ray_query = true;
   }
   struct ac_compiler_info ac = {.gfx_level = GFX10_3};
   struct radv_compiler_info compiler = {
      .ac = &ac, .key = {.cs_wave_size = preferred, .ge_wave_size = 64,
                        .ps_wave_size = 32, .rt_wave_size = 64,
                        .no_implicit_varying_subgroup_size = implicit_off},
      .subgroup_size = 64, .min_subgroup_size = 32, .max_subgroup_size = 64};
   struct radv_shader_stage_key key = {.subgroup_required_size = required / 32,
      .subgroup_allow_varying = varying, .subgroup_require_full = full};
   bool variable = varying || (modern && !implicit_off);
   unsigned def = feature == 3 ? 64 : preferred;
   unsigned expected = required ? required : (!variable && full ? 64 :
      (local <= 32 ? 32 : ((feature == 1 || feature == 2) && local % 64 == 0 ? 64 : def)));
   unsigned api = required ? required : (!variable ? 64 : expected);
   radv_shader_choose_subgroup_size(&compiler, b.shader, &key, modern ? 0x10600 : 0x10500);
   if (b.shader->info.api_subgroup_size != api || b.shader->info.min_subgroup_size != expected || b.shader->info.max_subgroup_size != expected)
      fprintf(stderr, "local=%u preferred=%u required=%u varying=%u full=%u modern=%u implicit_off=%u feature=%u actual=%u expected=%u min=%u max=%u\n",
              local, preferred, required, varying, full, modern, implicit_off, feature,
              b.shader->info.api_subgroup_size, api, b.shader->info.min_subgroup_size, b.shader->info.max_subgroup_size);
   CHECK(b.shader->info.min_subgroup_size == expected);
   CHECK(b.shader->info.max_subgroup_size == expected);
   CHECK(b.shader->info.api_subgroup_size == api);
   CHECK(b.shader->info.uses_wide_subgroup_intrinsics == (feature == 1));
   ralloc_free(b.shader);
   return 1;
}

static unsigned stage_case(mesa_shader_stage stage, enum amd_gfx_level level,
                           unsigned ge_wave, bool query)
{
   nir_shader_compiler_options options = {0};
   nir_builder b = nir_builder_init_simple_shader(stage, &options, "stage chooser");
   b.shader->info.workgroup_size[0] = 64;
   b.shader->info.workgroup_size[1] = b.shader->info.workgroup_size[2] = 1;
   if (query) {
      nir_variable *var = nir_variable_create(b.shader, nir_var_shader_temp, glsl_uint_type(), "query metadata");
      var->data.ray_query = true;
   }
   struct ac_compiler_info ac = {.gfx_level = level};
   struct radv_compiler_info compiler = {.ac = &ac,
      .key = {.cs_wave_size = 32, .ge_wave_size = ge_wave, .ps_wave_size = 32, .rt_wave_size = 64},
      .subgroup_size = 64, .min_subgroup_size = 32, .max_subgroup_size = 64};
   struct radv_shader_stage_key key = {.subgroup_allow_varying = true};
   unsigned expected = ge_wave;
   if (stage == MESA_SHADER_GEOMETRY && level >= GFX10 && level <= GFX10_3) expected = 64;
   else if (mesa_shader_stage_is_rt(stage)) expected = 64;
   else if (stage == MESA_SHADER_FRAGMENT) expected = query ? 64 : 32;
   else if (stage == MESA_SHADER_TASK) expected = query ? 64 : 32;
   else if (stage == MESA_SHADER_MESH) expected = query ? 64 : ge_wave;
   radv_shader_choose_subgroup_size(&compiler, b.shader, &key, 0x10600);
   CHECK(b.shader->info.max_subgroup_size == expected);
   CHECK(b.shader->info.min_subgroup_size == (stage == MESA_SHADER_GEOMETRY ? ge_wave : expected));
   CHECK(b.shader->info.api_subgroup_size == expected);
   CHECK(b.shader->info.ray_queries == query);
   ralloc_free(b.shader);
   return 1;
}

int main(void)
{
   glsl_type_singleton_init_or_ref();
   unsigned cases = 0;
   unsigned locals[] = {1, 16, 31, 32, 33, 48, 64, 65, 96, 128};
   for (unsigned l = 0; l < ARRAY_SIZE(locals); l++)
      for (unsigned p = 32; p <= 64; p += 32)
         for (unsigned r = 0; r <= 64; r += 32)
            for (unsigned flags = 0; flags < 16; flags++)
               for (unsigned feature = 0; feature < 4; feature++) {
                  bool full = flags & 2;
                  if (full && locals[l] % (r ? r : 64)) continue;
                  cases += run(locals[l], p, r, flags & 1, full,
                               flags & 4, flags & 8, feature);
               }
   unsigned stages = 0;
   mesa_shader_stage stage_list[] = {MESA_SHADER_VERTEX, MESA_SHADER_TESS_CTRL, MESA_SHADER_TESS_EVAL,
      MESA_SHADER_GEOMETRY, MESA_SHADER_FRAGMENT, MESA_SHADER_TASK, MESA_SHADER_MESH, MESA_SHADER_RAYGEN};
   for (unsigned s = 0; s < ARRAY_SIZE(stage_list); s++)
      for (unsigned level = 0; level < 2; level++)
         for (unsigned ge = 32; ge <= 64; ge += 32)
            for (unsigned query = 0; query < 2; query++)
               stages += stage_case(stage_list[s], level ? GFX10_3 : GFX9, ge, query);
   printf("{\"full_actual_chooser_cases\":%u,\"compute_cases\":%u,\"other_stage_cases\":%u,\"real_radv_records\":true,\"real_nir_gather\":true,\"native_execution\":false}\n", cases + stages, cases, stages);
   glsl_type_singleton_decref();
}
