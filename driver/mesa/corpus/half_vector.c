/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include "util/ralloc.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "transform.h"

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); abort(); } } while (0)

static uint32_t widen(uint16_t bits)
{
   _Float16 half;
   float full;
   uint32_t result;
   memcpy(&half, &bits, sizeof(half));
   full = (float)half;
   memcpy(&result, &full, sizeof(result));
   return result;
}

/* Deliberately small evaluator for this fixture's constructed NIR. It tests
 * source-channel composition on the actual replacement graph, not a parallel
 * implementation of the transformation. Floating widening uses the host ABI;
 * PS5 denorm/NaN behavior and ISA costs still require separate qualification. */
static uint64_t evaluate(nir_def *def, unsigned channel, unsigned invocation)
{
   nir_instr *instr = nir_def_instr(def);
   if (instr->type == nir_instr_type_load_const)
      return nir_instr_as_load_const(instr)->value[channel].u64 & u_bit_consecutive64(0, def->bit_size);
   if (instr->type == nir_instr_type_intrinsic) {
      CHECK(nir_instr_as_intrinsic(instr)->intrinsic == nir_intrinsic_load_local_invocation_index);
      return invocation;
   }
   CHECK(instr->type == nir_instr_type_alu);
   nir_alu_instr *alu = nir_instr_as_alu(instr);
   if (nir_op_is_vec(alu->op))
      return evaluate(alu->src[channel].src.ssa, alu->src[channel].swizzle[0], invocation);
   if (alu->op == nir_op_mov)
      return evaluate(alu->src[0].src.ssa, alu->src[0].swizzle[channel], invocation);
   if (alu->op == nir_op_f2f32)
      return widen(evaluate(alu->src[0].src.ssa, alu->src[0].swizzle[channel], invocation));
   if (alu->op == nir_op_ine) {
      uint64_t a = evaluate(alu->src[0].src.ssa, alu->src[0].swizzle[channel], invocation);
      uint64_t c = evaluate(alu->src[1].src.ssa, alu->src[1].swizzle[channel], invocation);
      return a != c;
   }
   CHECK(alu->op == nir_op_bcsel);
   unsigned selected = evaluate(alu->src[0].src.ssa, alu->src[0].swizzle[channel], invocation) ? 1 : 2;
   return evaluate(alu->src[selected].src.ssa, alu->src[selected].swizzle[channel], invocation);
}

static unsigned cases, values;
static void shape(unsigned components, unsigned mode)
{
   nir_shader_compiler_options options = {.support_16bit_alu = true};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &options, "vector half select");
   b.shader->info.workgroup_size[0] = 64;
   b.shader->info.workgroup_size[1] = b.shader->info.workgroup_size[2] = 1;
   static const uint16_t inputs[] = {0, 0x8000, 0x3c00, 0xbc00, 0x7c00, 0xfc00,
                                    0x7e00, 0x7c01, 1, 0x8001, 0x03ff, 0x0400, 0x7bff, 0xfbff};
   nir_def *left[NIR_MAX_VEC_COMPONENTS], *right[NIR_MAX_VEC_COMPONENTS];
   for (unsigned c = 0; c < components; c++) {
      left[c] = nir_imm_intN_t(&b, inputs[c % ARRAY_SIZE(inputs)], mode == 4 ? 64 : 16);
      right[c] = nir_imm_intN_t(&b, inputs[(c + 3) % ARRAY_SIZE(inputs)], mode == 4 ? 64 : 16);
   }
   nir_def *a = nir_f2f32(&b, nir_vec(&b, left, components));
   nir_def *c = nir_f2f32(&b, nir_vec(&b, right, components));
   for (unsigned i = 0; i < components; i++) {
      nir_def_as_alu(a)->src[0].swizzle[i] = (i + 1) % components;
      nir_def_as_alu(c)->src[0].swizzle[i] = components - i - 1;
   }
   unsigned controls = mode == 1 ? nir_fp_preserve_sz_inf_nan | nir_fp_no_contract : 0;
   nir_def_as_alu(a)->fp_math_ctrl = controls;
   nir_def_as_alu(c)->fp_math_ctrl = mode == 2 ? nir_fp_preserve_sz_inf_nan : controls;
   nir_def *condition = nir_ine_imm(&b, nir_load_local_invocation_index(&b), 0);
   if (mode == 5) {
      nir_def *conditions[NIR_MAX_VEC_COMPONENTS];
      for (unsigned i = 0; i < components; i++)
         conditions[i] = nir_ine_imm(&b, nir_load_local_invocation_index(&b), i & 1);
      condition = nir_vec(&b, conditions, components);
   }
   nir_def *selected = nir_bcsel(&b, condition, a, c);
   for (unsigned i = 0; i < components; i++) {
      nir_def_as_alu(selected)->src[1].swizzle[i] = components - i - 1;
      nir_def_as_alu(selected)->src[2].swizzle[i] = (i + 2) % components;
   }
   nir_store_ssbo(&b, selected, nir_imm_int(&b, 0), nir_imm_int(&b, 0), .write_mask = BITFIELD_MASK(components));
   if (mode == 3)
      nir_store_ssbo(&b, a, nir_imm_int(&b, 0), nir_imm_int(&b, 64), .write_mask = BITFIELD_MASK(components));
   uint64_t expected[2][NIR_MAX_VEC_COMPONENTS];
   for (unsigned lane = 0; lane < 2; lane++)
      for (unsigned i = 0; i < components; i++)
         expected[lane][i] = evaluate(selected, i, lane);
   nir_intrinsic_instr *store = NULL;
   nir_foreach_function_impl(impl, b.shader) nir_foreach_block(block, impl) nir_foreach_instr(instr, block)
      if (instr->type == nir_instr_type_intrinsic && nir_instr_as_intrinsic(instr)->intrinsic == nir_intrinsic_store_ssbo && !store)
         store = nir_instr_as_intrinsic(instr);
   CHECK(store);
   b.fp_math_ctrl = nir_fp_no_contract;
   bool progress = nir_shader_instructions_pass(b.shader, radv_nir_select_half_vector_before_f32, nir_metadata_control_flow, NULL);
   CHECK(progress == (mode < 2 || mode == 5));
   CHECK(b.fp_math_ctrl == nir_fp_no_contract);
   nir_opt_dce(b.shader);
   nir_def *result = store->src[0].ssa;
   if (progress) {
      CHECK(nir_def_as_alu(result)->op == nir_op_f2f32);
      CHECK(nir_def_as_alu(result)->fp_math_ctrl == controls);
      CHECK(nir_def_as_alu(nir_def_as_alu(result)->src[0].src.ssa)->op == nir_op_bcsel);
   }
   for (unsigned lane = 0; lane < 2; lane++)
      for (unsigned i = 0; i < components; i++) {
         CHECK(expected[lane][i] == evaluate(result, i, lane));
         values++;
      }
   CHECK(!nir_shader_instructions_pass(b.shader, radv_nir_select_half_vector_before_f32, nir_metadata_control_flow, NULL));
   cases++;
   ralloc_free(b.shader);
}

int main(void)
{
   unsigned widths[] = {1, 2, 3, 4, 8, 16};
   for (unsigned n = 0; n < ARRAY_SIZE(widths); n++)
      for (unsigned mode = 0; mode < 6; mode++) shape(widths[n], mode);
   unsigned exhaustive = 0;
   for (unsigned bits = 0; bits < 65536; bits++)
      for (unsigned condition = 0; condition < 2; condition++) {
         uint16_t a = bits, b = bits ^ 0xffffu;
         CHECK((condition ? widen(a) : widen(b)) == widen(condition ? a : b));
         exhaustive++;
      }
   printf("{\"structural_cases\":%u,\"actual_nir_channel_values\":%u,\"host_half_encoding_cases\":%u,\"native_execution\":false}\n", cases, values, exhaustive);
   return 0;
}
