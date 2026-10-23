/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); abort(); } } while (0)

static uint32_t evaluate(nir_def *def, unsigned component, unsigned lane)
{
   nir_instr *instr = nir_def_instr(def);
   if (instr->type == nir_instr_type_load_const)
      return nir_instr_as_load_const(instr)->value[component].u32;
   if (instr->type == nir_instr_type_intrinsic) {
      nir_intrinsic_instr *intrin = nir_instr_as_intrinsic(instr);
      if (intrin->intrinsic == nir_intrinsic_load_subgroup_invocation) return lane;
      CHECK(intrin->intrinsic == nir_intrinsic_shuffle);
      unsigned source_lane = evaluate(intrin->src[1].ssa, 0, lane);
      return evaluate(intrin->src[0].ssa, component, source_lane);
   }
   CHECK(instr->type == nir_instr_type_alu);
   nir_alu_instr *alu = nir_instr_as_alu(instr);
   uint32_t a = evaluate(alu->src[0].src.ssa, alu->src[0].swizzle[component], lane);
   if (alu->op == nir_op_mov) return a;
   uint32_t b = evaluate(alu->src[1].src.ssa, alu->src[1].swizzle[component], lane);
   if (alu->op == nir_op_ixor) return a ^ b;
   if (alu->op == nir_op_iadd) return a + b;
   if (alu->op == nir_op_iand) return a & b;
   CHECK(false);
   return 0;
}

static unsigned checked, shapes;
static void shape(unsigned wave, unsigned xor_mask)
{
   nir_shader_compiler_options opts = {0};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &opts, "subgroup lane oracle");
   b.shader->info.min_subgroup_size = b.shader->info.max_subgroup_size = wave;
   nir_def *lane = nir_load_subgroup_invocation(&b);
   nir_def *value = nir_iadd_imm(&b, lane, 100);
   nir_def *shuffle = nir_shuffle_xor(&b, value, nir_imm_int(&b, xor_mask));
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
   uint64_t masks[] = {UINT64_MAX, UINT64_C(0x5555555555555555), 31,
                       wave == 64 ? UINT64_C(0xe000000000000000) : UINT64_C(0xe0000000)};
   for (unsigned m = 0; m < ARRAY_SIZE(masks); m++)
      for (unsigned current = 0; current < wave; current++) {
         unsigned source = current ^ xor_mask;
         /* SPIR-V leaves values from inactive source lanes undefined. Check
          * only participating source/destination lanes and retain that limit. */
         if (!(masks[m] & (UINT64_C(1) << current)) || source >= wave ||
             !(masks[m] & (UINT64_C(1) << source))) continue;
         CHECK(evaluate(result, 0, current) == 100 + source);
         checked++;
      }
   shapes++;
   ralloc_free(b.shader);
}
int main(void)
{
   unsigned masks[] = {1, 2, 8, 16, 31};
   for (unsigned wave = 32; wave <= 64; wave *= 2)
      for (unsigned i = 0; i < ARRAY_SIZE(masks); i++) shape(wave, masks[i]);
   printf("{\"actual_nir_shuffle_shapes\":%u,\"defined_active_lane_values\":%u,\"lds_or_barrier_ops\":0,\"native_execution\":false}\n", shapes, checked);
}
