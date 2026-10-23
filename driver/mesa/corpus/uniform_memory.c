/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include "ac_nir.h"
#include <stdio.h>
#include <stdlib.h>
#include "callbacks.h"
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); abort(); } } while (0)
static void shape(unsigned mode)
{
   nir_shader_compiler_options options = {0};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &options, "uniform memory");
   unsigned access = mode == 2 ? 0 : ACCESS_NON_WRITEABLE | ACCESS_CAN_REORDER;
   if (mode == 3) access |= ACCESS_VOLATILE;
   if (mode == 4) access |= ACCESS_COHERENT;
   if (mode == 5) access |= ACCESS_ATOMIC;
   nir_def *address = mode == 1 ? nir_u2u64(&b, nir_load_local_invocation_index(&b)) : nir_imm_int64(&b, 0x10000);
   nir_def *value = mode == 5 ? nir_load_ssbo(&b, 1, 64, nir_imm_int(&b, 0), nir_imm_int(&b, 0), .access = access, .align_mul = 8)
                             : nir_load_global(&b, 1, 32, address, .access = access, .align_mul = 4);
   nir_intrinsic_instr *load = nir_instr_as_intrinsic(nir_def_instr(value));
   nir_store_ssbo(&b, value, nir_imm_int(&b, 1), nir_imm_int(&b, 0), .write_mask = 1);
   ac_nir_flag_smem_for_loads(b.shader, GFX10_3, mode == 6);
   bool expected = mode == 0 || mode == 4;
   CHECK(!!(nir_intrinsic_access(load) & ACCESS_SMEM_AMD) == expected);
   if (mode == 1) CHECK(value->divergent);
   if (mode == 0 || mode == 4 || mode == 6) CHECK(!value->divergent);
   printf("{\"mode\":%u,\"smem_selected\":%s,\"divergent\":%s}\n", mode,
          expected ? "true" : "false", value->divergent ? "true" : "false");
   fflush(stdout);
   ralloc_free(b.shader);
}
int main(void)
{
   for (unsigned mode = 0; mode < 7; mode++) shape(mode);
   return 0;
}
