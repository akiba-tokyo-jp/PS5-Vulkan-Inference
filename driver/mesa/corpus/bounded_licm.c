/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include "util/ralloc.h"
#include <stdio.h>
#include <stdlib.h>
#include "transform.h"
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); abort(); } } while (0)
static void shape(unsigned mode, bool bounded)
{
   nir_shader_compiler_options options = {0};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &options, "bounded LICM");
   b.shader->info.workgroup_size[0] = 64;
   b.shader->info.workgroup_size[1] = b.shader->info.workgroup_size[2] = 1;
   nir_def *base = nir_load_local_invocation_index(&b);
   nir_push_loop(&b);
   nir_def *stop = nir_load_ssbo(&b, 1, 32, nir_imm_int(&b, 0), nir_imm_int(&b, 0), .access = ACCESS_VOLATILE, .align_mul = 4);
   nir_push_if(&b, nir_ine_imm(&b, stop, 0));
   nir_jump(&b, nir_jump_break);
   nir_pop_if(&b, NULL);
   nir_def *value;
   if (mode == 0) value = nir_iadd(&b, base, nir_imm_int(&b, 17));
   else if (mode == 1) value = nir_imul(&b, base, nir_imm_int(&b, 16));
   else if (mode == 2) value = nir_fadd(&b, base, nir_imm_float(&b, 2.0));
   else if (mode == 3) value = nir_iadd(&b, nir_vec2(&b, base, base), nir_imm_int(&b, 17));
   else if (mode == 4) value = nir_udiv(&b, base, nir_imm_int(&b, 3));
   else {
      unsigned access = ACCESS_CAN_REORDER | ACCESS_NON_WRITEABLE | ACCESS_SMEM_AMD;
      if (mode != 5) access |= ACCESS_CAN_SPECULATE;
      if (mode == 7) access |= ACCESS_VOLATILE;
      if (mode == 8) access &= ~ACCESS_NON_WRITEABLE;
      value = nir_load_global(&b, mode == 9 ? 4 : 1, 32, nir_imm_int64(&b, 0x10000), .access = access, .align_mul = 4);
   }
   nir_store_ssbo(&b, value, nir_imm_int(&b, 0), nir_imm_int(&b, 16), .write_mask = BITFIELD_MASK(value->num_components));
   nir_pop_loop(&b, NULL);
   nir_block *before = nir_def_block(value);
   nir_opt_licm_filter_cb filter = bounded ? radv_nir_bounded_licm_filter : radv_nir_late_licm_filter;
   nir_opt_licm(b.shader, filter);
   bool expected = bounded ? (mode == 0 || mode == 1 || mode == 6) : (mode <= 4 || mode == 6 || mode == 9);
   CHECK((before != nir_def_block(value)) == expected);
   CHECK(!nir_opt_licm(b.shader, filter));
   ralloc_free(b.shader);
}
int main(void)
{
   for (unsigned mode = 0; mode < 10; mode++)
      for (unsigned bounded = 0; bounded < 2; bounded++) shape(mode, bounded);
   puts("{\"actual_nir_licm_cases\":20,\"bounded_hoists_permitted_shapes\":3,\"control_hoists_permitted_shapes\":7,\"native_execution\":false}");
   return 0;
}
