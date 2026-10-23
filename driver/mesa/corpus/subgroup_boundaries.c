/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); exit(1); } } while (0)

static uint32_t evaluate(nir_def *def, unsigned component, unsigned lane, unsigned subgroup_base)
{
   nir_instr *instr = nir_def_instr(def);
   if (instr->type == nir_instr_type_load_const)
      return nir_instr_as_load_const(instr)->value[component].u32;
   if (instr->type == nir_instr_type_intrinsic) {
      nir_intrinsic_instr *intrin = nir_instr_as_intrinsic(instr);
      if (intrin->intrinsic == nir_intrinsic_load_subgroup_invocation) return lane;
      if (intrin->intrinsic == nir_intrinsic_load_local_invocation_index) return subgroup_base + lane;
      CHECK(intrin->intrinsic == nir_intrinsic_shuffle);
      unsigned source_lane = evaluate(intrin->src[1].ssa, 0, lane, subgroup_base);
      return evaluate(intrin->src[0].ssa, component, source_lane, subgroup_base);
   }
   CHECK(instr->type == nir_instr_type_alu);
   nir_alu_instr *alu = nir_instr_as_alu(instr);
   uint32_t a = evaluate(alu->src[0].src.ssa, alu->src[0].swizzle[component], lane, subgroup_base);
   if (alu->op == nir_op_mov) return a;
   uint32_t b = evaluate(alu->src[1].src.ssa, alu->src[1].swizzle[component], lane, subgroup_base);
   if (alu->op == nir_op_ixor) return a ^ b;
   if (alu->op == nir_op_iadd) return a + b;
   if (alu->op == nir_op_isub) return a - b;
   if (alu->op == nir_op_iand) return a & b;
   CHECK(false);
   return 0;
}

static unsigned checked, shapes, subgroups, excluded;
static void shape(unsigned wave, unsigned delta, unsigned op, unsigned local)
{
   nir_shader_compiler_options opts = {0};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &opts, "subgroup lane oracle");
   b.shader->info.min_subgroup_size = b.shader->info.max_subgroup_size = wave;
   b.shader->info.workgroup_size[0] = local;
   b.shader->info.workgroup_size[1] = b.shader->info.workgroup_size[2] = 1;
   nir_def *value = nir_iadd_imm(&b, nir_load_local_invocation_index(&b), 100);
   nir_def *shuffle = op == 0 ? nir_shuffle_xor(&b, value, nir_imm_int(&b, delta)) :
                      op == 1 ? nir_shuffle_up(&b, value, nir_imm_int(&b, delta)) :
                                nir_shuffle_down(&b, value, nir_imm_int(&b, delta));
   nir_store_ssbo(&b, shuffle, nir_imm_int(&b, 0), nir_imm_int(&b, 0), .write_mask = 1);
   nir_lower_subgroups_options lower = {
      .subgroup_size = wave, .ballot_bit_size = wave, .ballot_components = 1,
      .lower_relative_shuffle = true};
   CHECK(nir_lower_subgroups(b.shader, &lower));
   nir_opt_dce(b.shader);
   nir_def *result = NULL;
   unsigned memory_ops = 0;
   nir_foreach_function_impl(impl, b.shader) nir_foreach_block(block, impl) nir_foreach_instr(instr, block)
      if (instr->type == nir_instr_type_intrinsic) {
         nir_intrinsic_instr *intrin = nir_instr_as_intrinsic(instr);
         if (intrin->intrinsic == nir_intrinsic_store_ssbo) result = intrin->src[0].ssa;
         memory_ops += intrin->intrinsic == nir_intrinsic_load_shared || intrin->intrinsic == nir_intrinsic_store_shared || intrin->intrinsic == nir_intrinsic_barrier;
      }
   CHECK(result && memory_ops == 0);
   for (unsigned base = 0; base < local; base += wave) {
      unsigned active = MIN2(wave, local - base);
      uint64_t active_mask = active == 64 ? UINT64_MAX : (UINT64_C(1) << active) - 1;
      unsigned last = MIN2(active, 3);
      uint64_t masks[] = {active_mask, active_mask & UINT64_C(0x5555555555555555),
                         active_mask & 31, ((UINT64_C(1) << last) - 1) << (active - last)};
      for (unsigned m = 0; m < ARRAY_SIZE(masks); m++)
         for (unsigned current = 0; current < active; current++) {
            if (!(masks[m] & (UINT64_C(1) << current))) continue;
            unsigned source = op == 0 ? current ^ delta : op == 1 ? current - delta : current + delta;
            if (source >= active || !(masks[m] & (UINT64_C(1) << source))) { excluded++; continue; }
            CHECK(evaluate(result, 0, current, base) == 100 + base + source);
            checked++;
         }
      subgroups++;
   }
   shapes++;
   ralloc_free(b.shader);
}
int main(void)
{
   unsigned deltas[] = {1, 2, 8, 16, 31, 32, 63};
   unsigned locals[] = {1, 5, 16, 31, 32, 33, 48, 63, 64, 65, 96, 127, 128};
   for (unsigned wave = 32; wave <= 64; wave *= 2)
      for (unsigned op = 0; op < 3; op++)
         for (unsigned d = 0; d < ARRAY_SIZE(deltas); d++)
            for (unsigned l = 0; l < ARRAY_SIZE(locals); l++) shape(wave, deltas[d], op, locals[l]);
   printf("{\"actual_nir_shuffle_shapes\":%u,\"partial_or_full_subgroups\":%u,\"defined_active_lane_values\":%u,\"undefined_source_cases_excluded\":%u,\"lds_or_barrier_ops\":0,\"native_execution\":false}\n", shapes, subgroups, checked, excluded);
}
