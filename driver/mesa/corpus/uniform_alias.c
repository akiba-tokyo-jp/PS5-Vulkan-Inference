/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include "ac_nir.h"
#include <stdio.h>
#include <stdlib.h>
#include "callbacks.h"
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); exit(1); } } while (0)

static unsigned cases, scalar_cases, alias_cases, barrier_cases;
static void shape(unsigned address_kind, unsigned access_kind, unsigned context,
                  bool legacy, bool llvm, unsigned load_kind)
{
   const unsigned accesses[] = {ACCESS_NON_WRITEABLE | ACCESS_CAN_REORDER,
      ACCESS_NON_WRITEABLE, ACCESS_CAN_REORDER, 0,
      ACCESS_NON_WRITEABLE | ACCESS_VOLATILE,
      ACCESS_NON_WRITEABLE | ACCESS_COHERENT,
      ACCESS_VOLATILE};
   unsigned access = accesses[access_kind];
   nir_shader_compiler_options opts = {0};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &opts, "uniform alias proof");
   b.shader->info.workgroup_size[0] = 64;
   b.shader->info.workgroup_size[1] = b.shader->info.workgroup_size[2] = 1;
   nir_def *offset = nir_imm_int(&b, 0);
   if (address_kind == 1) offset = nir_channel(&b, nir_load_workgroup_id(&b), 0);
   if (address_kind == 2) offset = nir_load_local_invocation_index(&b);
   if (address_kind == 3) offset = nir_read_first_invocation(&b, nir_load_local_invocation_index(&b));
   offset = nir_ishl_imm(&b, offset, 3);
   nir_def *global = nir_iadd_imm(&b, nir_u2u64(&b, offset), 0x10000);
   if (context == 2) {
      /* Only mutable loads are paired with an aliasing store: do not manufacture
       * contradictory NON_WRITEABLE metadata to make an illegal scalarization. */
      CHECK(access_kind == 3);
      if (load_kind == 0) nir_store_global(&b, nir_imm_int(&b, 123), global, .write_mask=1, .align_mul=8);
      else nir_store_ssbo(&b, nir_imm_int(&b, 123), nir_imm_int(&b, 0), offset, .write_mask=1, .align_mul=8);
      alias_cases++;
   }
   if (context) {
      nir_barrier(&b, .execution_scope=SCOPE_NONE, .memory_scope=SCOPE_DEVICE,
         .memory_semantics=NIR_MEMORY_ACQ_REL, .memory_modes=nir_var_mem_global | nir_var_mem_ssbo);
      barrier_cases++;
   }
   nir_def *value;
   if (load_kind == 0) value = nir_load_global(&b, 1, 32, global, .access=access, .align_mul=8);
   else value = nir_load_ssbo(&b, 1, load_kind == 2 ? 64 : 32, nir_imm_int(&b, 0), offset,
      .access=access | (load_kind == 2 ? ACCESS_ATOMIC : 0), .align_mul=8);
   nir_intrinsic_instr *load = nir_instr_as_intrinsic(nir_def_instr(value));
   nir_store_ssbo(&b, value, nir_imm_int(&b, 1), nir_imm_int(&b, 0), .write_mask=1, .align_mul=8);
   ac_nir_flag_smem_for_loads(b.shader, legacy ? GFX7 : GFX10_3, llvm);
   bool proof = access_kind <= 2 || access_kind == 5;
   bool expected = address_kind != 2 && proof && !llvm && load_kind != 2 && !(legacy && access_kind == 5);
   bool actual = nir_intrinsic_access(load) & ACCESS_SMEM_AMD;
   if (actual != expected) fprintf(stderr, "address=%u access=%u context=%u legacy=%u llvm=%u load=%u divergent=%u actual=%u expected=%u\n", address_kind, access_kind, context, legacy, llvm, load_kind, value->divergent, actual, expected);
   CHECK(actual == expected);
   if (address_kind == 2) CHECK(value->divergent);
   if (expected) CHECK(!value->divergent);
   if (context == 2) CHECK(!actual);
   cases++; scalar_cases += actual;
   ralloc_free(b.shader);
}

int main(void)
{
   for (unsigned a = 0; a < 4; a++) for (unsigned access = 0; access < 7; access++)
      for (unsigned context = 0; context < 3; context++) {
         if (context == 2 && access != 3) continue;
         for (unsigned legacy = 0; legacy < 2; legacy++) for (unsigned llvm = 0; llvm < 2; llvm++)
            for (unsigned kind = 0; kind < 3; kind++) shape(a, access, context, legacy, llvm, kind);
      }
   printf("{\"actual_divergence_and_smem_cases\":%u,\"smem_selected\":%u,\"alias_store_negative_cases\":%u,\"barrier_cases\":%u,\"native_execution\":false}\n", cases, scalar_cases, alias_cases, barrier_cases);
}
