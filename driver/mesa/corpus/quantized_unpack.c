/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); abort(); } } while (0)

static unsigned shaped, checked;
static void dynamic_shape(bool is_signed)
{
   nir_shader_compiler_options opts = {.has_bfe = true};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &opts, "dynamic byte extraction");
   nir_def *input = nir_load_local_invocation_index(&b);
   nir_def *unpack = is_signed ? nir_ibfe_imm(&b, input, 8, 8) : nir_ubfe_imm(&b, input, 8, 8);
   nir_store_ssbo(&b, unpack, nir_imm_int(&b, 0), nir_imm_int(&b, 0), .write_mask = 1);
   nir_opt_algebraic(b.shader);
   nir_opt_dce(b.shader);
   unsigned extract = 0;
   nir_foreach_function_impl(impl, b.shader) nir_foreach_block(block, impl) nir_foreach_instr(instr, block)
      if (instr->type == nir_instr_type_alu)
         extract += nir_instr_as_alu(instr)->op == (is_signed ? nir_op_extract_i8 : nir_op_extract_u8);
   CHECK(extract == 1);
   shaped++;
   ralloc_free(b.shader);
}

static void numeric(unsigned packed, unsigned width, unsigned offset, bool is_signed, unsigned scale_bits)
{
   nir_shader_compiler_options opts = {.has_bfe = true};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &opts, "unpack numeric");
   b.fp_math_ctrl = nir_fp_preserve_sz_inf_nan | nir_fp_no_contract;
   nir_def *input = nir_imm_int(&b, packed);
   nir_def *unpack = is_signed ? nir_ibfe_imm(&b, input, offset, width) : nir_ubfe_imm(&b, input, offset, width);
   nir_def *converted = is_signed ? nir_i2f32(&b, unpack) : nir_u2f32(&b, unpack);
   nir_def *scaled = nir_fmul(&b, converted, nir_imm_int(&b, scale_bits));
   nir_store_ssbo(&b, scaled, nir_imm_int(&b, 0), nir_imm_int(&b, 0), .write_mask = 1);
   nir_opt_constant_folding(b.shader);
   nir_opt_dce(b.shader);
   nir_intrinsic_instr *store = NULL;
   nir_foreach_function_impl(impl, b.shader) nir_foreach_block(block, impl) nir_foreach_instr(instr, block)
      if (instr->type == nir_instr_type_intrinsic && nir_instr_as_intrinsic(instr)->intrinsic == nir_intrinsic_store_ssbo)
         store = nir_instr_as_intrinsic(instr);
   CHECK(store && nir_src_is_const(store->src[0]));
   unsigned actual_bits = nir_src_as_uint(store->src[0]);
   float actual, scale;
   memcpy(&actual, &actual_bits, 4); memcpy(&scale, &scale_bits, 4);
   int decoded = (packed >> offset) & ((1u << width) - 1);
   if (is_signed && (decoded & (1u << (width - 1)))) decoded -= 1u << width;
   float expected = (float)decoded * scale;
   unsigned expected_bits; memcpy(&expected_bits, &expected, 4);
   CHECK(isnan(expected) ? isnan(actual) : expected_bits == actual_bits);
   checked++;
   ralloc_free(b.shader);
}

int main(void)
{
   dynamic_shape(false); dynamic_shape(true);
   unsigned scales[] = {0x3e000000, 0xbe000000, 0, 0x80000000, 0x7f800000, 1, 0x7fc00000};
   for (unsigned packed = 0; packed < 256; packed++)
      for (unsigned sign = 0; sign < 2; sign++)
         for (unsigned i = 0; i < ARRAY_SIZE(scales); i++) {
            numeric(packed, 4, 0, sign, scales[i]);
            numeric(packed, 4, 4, sign, scales[i]);
            numeric(packed, 8, 0, sign, scales[i]);
         }
   printf("{\"existing_dynamic_byte_combines\":%u,\"actual_nir_numeric_cases\":%u,\"native_execution\":false}\n", shaped, checked);
}
