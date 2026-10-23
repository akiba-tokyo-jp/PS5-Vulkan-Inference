/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include "ac_nir.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "callbacks.h"
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); abort(); } } while (0)

static unsigned ranges(nir_shader *shader, unsigned char bytes[64])
{
   unsigned count = 0;
   memset(bytes, 0, 64);
   nir_foreach_function_impl(impl, shader) nir_foreach_block(block, impl) nir_foreach_instr(instr, block) {
      if (instr->type != nir_instr_type_intrinsic) continue;
      nir_intrinsic_instr *load = nir_instr_as_intrinsic(instr);
      if (load->intrinsic != nir_intrinsic_load_ssbo) continue;
      CHECK(nir_src_is_const(load->src[1]));
      unsigned offset = nir_src_as_uint(load->src[1]);
      unsigned size = load->def.num_components * load->def.bit_size / 8;
      CHECK(offset + size <= 64);
      memset(bytes + offset, 1, size);
      count++;
   }
   return count;
}

static void shape(unsigned mode)
{
   nir_shader_compiler_options opts = {0};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &opts, "memory vectorization");
   unsigned count = mode == 4 ? 3 : 2;
   unsigned access = mode == 3 ? 0 : ACCESS_NON_WRITEABLE | ACCESS_CAN_REORDER;
   if (mode == 2) access |= ACCESS_VOLATILE;
   nir_def *buffer = nir_imm_int(&b, 0);
   nir_def *loads[3];
   for (unsigned i = 0; i < count; i++) {
      loads[i] = nir_load_ssbo(&b, 1, 32, buffer, nir_imm_int(&b, i * 4 + (mode == 1 ? 2 : 0)),
                              .access = access, .align_mul = mode == 1 ? 2 : 4);
      if (mode == 3 && i == 0)
         nir_barrier(&b, .execution_scope = SCOPE_NONE, .memory_scope = SCOPE_DEVICE,
                            .memory_semantics = NIR_MEMORY_ACQ_REL, .memory_modes = nir_var_mem_ssbo);
   }
   nir_store_ssbo(&b, nir_vec(&b, loads, count), nir_imm_int(&b, 1), nir_imm_int(&b, 0), .write_mask = BITFIELD_MASK(count));
   unsigned char before[64], after[64];
   CHECK(ranges(b.shader, before) == count);
   struct ac_nir_config config = {GFX10_3, true};
   nir_load_store_vectorize_options vectorize = {
      .callback = ac_nir_mem_vectorize_callback, .cb_data = &config,
      .modes = nir_var_mem_ssbo, .bounds_checked_modes = nir_var_mem_ssbo,
      .robust_modes = mode == 4 ? nir_var_mem_ssbo : 0};
   nir_opt_load_store_vectorize(b.shader, &vectorize);
   nir_opt_constant_folding(b.shader);
   unsigned remaining = ranges(b.shader, after);
   CHECK(memcmp(before, after, 64) == 0);
   printf("{\"mode\":%u,\"before_loads\":%u,\"after_loads\":%u,\"identical_nir_access_bytes\":true}\n", mode, count, remaining);
   fflush(stdout);
   CHECK(remaining == ((mode <= 1 || mode == 4) ? 1 : count));
   ralloc_free(b.shader);
}
int main(void)
{
   for (unsigned mode = 0; mode < 5; mode++) shape(mode);
   return 0;
}
