/* SPDX-License-Identifier: MIT */
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include "nir/nir_constant_expressions.h"
#include "ac_nir.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "callbacks.h"
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); exit(1); } } while (0)

static unsigned backing_size = 256;

static nir_const_value eval(nir_def *d, unsigned c, unsigned index)
{
   nir_instr *i = nir_def_instr(d);
   if (i->type == nir_instr_type_load_const) return nir_instr_as_load_const(i)->value[c];
   if (i->type == nir_instr_type_intrinsic) {
      nir_intrinsic_instr *m = nir_instr_as_intrinsic(i);
      if (m->intrinsic == nir_intrinsic_load_local_invocation_index)
         return (nir_const_value){.u32 = index};
      CHECK(m->intrinsic == nir_intrinsic_load_ssbo || m->intrinsic == nir_intrinsic_load_ubo ||
            m->intrinsic == nir_intrinsic_load_global || m->intrinsic == nir_intrinsic_load_shared);
      unsigned src = m->intrinsic == nir_intrinsic_load_ssbo || m->intrinsic == nir_intrinsic_load_ubo ? 1 : 0;
      nir_const_value offset = eval(m->src[src].ssa, 0, index);
      uint64_t address = m->src[src].ssa->bit_size == 64 ? offset.u64 : offset.u32;
      if (m->intrinsic == nir_intrinsic_load_global) address -= 0x10000;
      if (m->intrinsic == nir_intrinsic_load_shared) address += nir_intrinsic_base(m);
      uint64_t value = 0;
      for (unsigned j = 0; j < d->bit_size / 8; j++)
         value |= ((address + c * d->bit_size / 8 + j) * 17 + 3) % 256 << (j * 8);
      return (nir_const_value){.u64=value};
   }
   CHECK(i->type == nir_instr_type_alu);
   nir_alu_instr *a = nir_instr_as_alu(i);
   nir_const_value src[NIR_ALU_MAX_INPUTS][NIR_MAX_VEC_COMPONENTS] = {0}, dst[NIR_MAX_VEC_COMPONENTS] = {0};
   nir_const_value *ptr[NIR_ALU_MAX_INPUTS];
   unsigned bits = nir_alu_type_get_type_size(nir_op_infos[a->op].output_type) ? 0 : d->bit_size;
   for (unsigned s = 0; s < nir_op_infos[a->op].num_inputs; s++) {
      ptr[s] = src[s];
      if (!bits && !nir_alu_type_get_type_size(nir_op_infos[a->op].input_types[s])) bits = a->src[s].src.ssa->bit_size;
      for (unsigned j = 0; j < nir_ssa_alu_instr_src_components(a, s); j++)
         src[s][j] = eval(a->src[s].src.ssa, a->src[s].swizzle[j], index);
   }
   nir_eval_const_opcode(a->op, dst, NULL, d->num_components, bits ? bits : 32, ptr, 0);
   return dst[c];
}

static bool selected(nir_intrinsic_op op, unsigned mode)
{
   const nir_intrinsic_op ops[] = {nir_intrinsic_load_ssbo, nir_intrinsic_load_global,
      nir_intrinsic_load_shared, nir_intrinsic_load_ubo, nir_intrinsic_store_ssbo,
      nir_intrinsic_store_global, nir_intrinsic_store_shared};
   return op == ops[mode];
}

static unsigned snapshot(nir_shader *shader, unsigned mode, unsigned index, unsigned char bytes[4096], unsigned char values[4096])
{
   memset(bytes, 0, 4096); memset(values, 0, 4096);
   unsigned count = 0;
   nir_foreach_function_impl(impl, shader) nir_foreach_block(block, impl) nir_foreach_instr(instr, block) {
      if (instr->type != nir_instr_type_intrinsic) continue;
      nir_intrinsic_instr *m = nir_instr_as_intrinsic(instr);
      if (!selected(m->intrinsic, mode)) continue;
      bool store = mode >= 4;
      unsigned src = mode == 0 || mode == 3 || mode == 6 ? 1 : mode == 4 ? 2 : store ? 1 : 0;
      nir_const_value evaluated = eval(m->src[src].ssa, 0, index);
      uint64_t address = m->src[src].ssa->bit_size == 64 ? evaluated.u64 : evaluated.u32;
      if (mode == 1 || mode == 5) address -= 0x10000;
      if (mode == 2 || mode == 6) address += nir_intrinsic_base(m);
      unsigned bits = store ? m->src[0].ssa->bit_size : m->def.bit_size;
      unsigned components = store ? m->num_components : m->def.num_components;
      for (unsigned c = 0; c < components; c++) {
         if (store && !(nir_intrinsic_write_mask(m) & BITFIELD_BIT(c))) continue;
         if (address + (c + 1) * bits / 8 > backing_size)
            fprintf(stderr, "mode=%u index=%u src=%u address=%llu bits=%u components=%u opcode=%s\n", mode, index, src, (unsigned long long)address, bits, components, nir_intrinsic_infos[m->intrinsic].name);
         CHECK(address + (c + 1) * bits / 8 <= backing_size);
         uint64_t value = store ? eval(m->src[0].ssa, c, index).u64 : 0;
         for (unsigned j = 0; j < bits / 8; j++) {
            bytes[address + c * bits / 8 + j] = 1;
            values[address + c * bits / 8 + j] = value >> (8 * j);
         }
      }
      count++;
   }
   return count;
}

static unsigned cases, merged, retained, byte_checks, overfetch_shapes, strict_tail_cases;
static void load_values(nir_shader *shader, unsigned index, uint32_t values[4])
{
   nir_foreach_function_impl(impl, shader) nir_foreach_block(block, impl) nir_foreach_instr(instr, block) {
      if (instr->type != nir_instr_type_intrinsic) continue;
      nir_intrinsic_instr *m = nir_instr_as_intrinsic(instr);
      if (m->intrinsic != nir_intrinsic_store_ssbo || !nir_src_is_const(m->src[1]) || nir_src_as_uint(m->src[1]) != 7) continue;
      for (unsigned c = 0; c < m->num_components; c++) values[c] = eval(m->src[0].ssa, c, index).u32;
   }
}
static void shape(unsigned mode, unsigned align, bool dynamic, unsigned bits, unsigned count, unsigned condition, bool strict_tail)
{
   nir_shader_compiler_options opts = {0};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &opts, "memory modes");
   bool store = mode >= 4;
   backing_size = strict_tail ? 4096 : 256;
   unsigned access = store || condition == 2 ? 0 : ACCESS_NON_WRITEABLE | ACCESS_CAN_REORDER;
   if (condition == 1) access |= ACCESS_VOLATILE;
   unsigned tail_base = strict_tail ? backing_size - count * bits / 8 : 0;
   nir_def *base = dynamic ? nir_ishl_imm(&b, nir_load_local_invocation_index(&b), 4) : nir_imm_int(&b, tail_base);
   nir_def *loads[4] = {0};
   unsigned misalign = !strict_tail && align == 1 ? 1 : 0;
   for (unsigned i = 0; i < count; i++) {
      unsigned off = i * bits / 8 + misalign;
      nir_def *offset = nir_iadd_imm(&b, base, off);
      nir_def *global = nir_iadd_imm(&b, nir_u2u64(&b, offset), 0x10000);
      nir_def *value = nir_imm_intN_t(&b, 0x12340000 + i * 0x123 + 17, bits);
      if (mode == 0) loads[i] = nir_load_ssbo(&b, 1, bits, nir_imm_int(&b, 0), offset, .access=access, .align_mul=align, .align_offset=(tail_base + off) % align);
      if (mode == 1) loads[i] = nir_load_global(&b, 1, bits, global, .access=access, .align_mul=align, .align_offset=(tail_base + off) % align);
      if (mode == 2) loads[i] = nir_load_shared(&b, 1, bits, offset, .access=access, .align_mul=align, .align_offset=(tail_base + off) % align);
      if (mode == 3) loads[i] = nir_load_ubo(&b, 1, bits, nir_imm_int(&b, 0), offset, .access=access, .align_mul=align, .align_offset=(tail_base + off) % align, .range=backing_size);
      if (mode == 4) nir_store_ssbo(&b, value, nir_imm_int(&b, 0), offset, .access=access, .align_mul=align, .align_offset=(tail_base + off) % align, .write_mask=1);
      if (mode == 5) nir_store_global(&b, value, global, .access=access, .align_mul=align, .align_offset=(tail_base + off) % align, .write_mask=1);
      if (mode == 6) nir_store_shared(&b, value, offset, .access=access, .align_mul=align, .align_offset=(tail_base + off) % align, .write_mask=1);
      if (condition == 2 && i + 1 < count)
         nir_barrier(&b, .execution_scope=SCOPE_NONE, .memory_scope=SCOPE_DEVICE,
            .memory_semantics=NIR_MEMORY_ACQ_REL, .memory_modes=nir_var_mem_ssbo | nir_var_mem_global | nir_var_mem_shared);
   }
   if (!store) nir_store_ssbo(&b, nir_vec(&b, loads, count), nir_imm_int(&b, 7), nir_imm_int(&b, 128), .write_mask=BITFIELD_MASK(count));
   nir_opt_constant_folding(b.shader);
   nir_opt_algebraic(b.shader);
   nir_opt_constant_folding(b.shader);
   unsigned char before[8][4096], before_values[8][4096]; uint32_t before_loads[8][4] = {0};
   for (unsigned i = 0; i < 8; i++) {
      CHECK(snapshot(b.shader, mode, i, before[i], before_values[i]) == count);
      if (!store) load_values(b.shader, i, before_loads[i]);
   }
   nir_variable_mode m = mode == 2 || mode == 6 ? nir_var_mem_shared : mode == 1 || mode == 5 ? nir_var_mem_global : mode == 3 ? nir_var_mem_ubo : nir_var_mem_ssbo;
   struct ac_nir_config config = {GFX10_3, true};
   nir_load_store_vectorize_options vectorize = {.callback=ac_nir_mem_vectorize_callback, .cb_data=&config,
      .modes=m, .bounds_checked_modes=m, .robust_modes=m};
   nir_opt_load_store_vectorize(b.shader, &vectorize);
   nir_opt_constant_folding(b.shader);
   unsigned left = count;
   bool extra = false;
   for (unsigned i = 0; i < 8; i++) {
      unsigned char after[4096], after_values[4096];
      left = snapshot(b.shader, mode, i, after, after_values);
      if (store) {
         CHECK(memcmp(before[i], after, backing_size) == 0);
         CHECK(memcmp(before_values[i], after_values, backing_size) == 0);
      } else {
         for (unsigned j = 0; j < backing_size; j++) { CHECK(!before[i][j] || after[j]); extra |= !before[i][j] && after[j]; }
         if (strict_tail) CHECK(memcmp(before[i], after, backing_size) == 0);
         uint32_t after_loads[4] = {0}; load_values(b.shader, i, after_loads);
         CHECK(memcmp(before_loads[i], after_loads, sizeof(after_loads)) == 0);
      }
      byte_checks++;
   }
   if (condition == 1 || (condition == 2 && mode != 3)) CHECK(left == count);
   CHECK(left <= count);
   if (extra) fprintf(stderr, "padded-read mode=%u alignment=%u dynamic=%u bits=%u count=%u condition=%u backing_bytes=256\n", mode, align, dynamic, bits, count, condition);
   merged += left < count; retained += left == count; overfetch_shapes += extra; strict_tail_cases += strict_tail; cases++;
   ralloc_free(b.shader);
}

int main(void)
{
   for (unsigned mode = 0; mode < 7; mode++)
      for (unsigned align = 1; align <= 16; align *= 2)
         for (unsigned dynamic = 0; dynamic < 2; dynamic++)
            for (unsigned bits = 8; bits <= 32; bits *= 2)
               for (unsigned count = 2; count <= 4; count++)
                  for (unsigned condition = 0; condition < 3; condition++)
                     shape(mode, align, dynamic, bits, count, condition, false);
   for (unsigned mode = 0; mode < 7; mode++)
      for (unsigned align = 1; align <= 16; align *= 2)
         for (unsigned bits = 8; bits <= 32; bits *= 2)
            for (unsigned count = 2; count <= 4; count++)
               for (unsigned condition = 0; condition < 3; condition++)
                  shape(mode, align, false, bits, count, condition, true);
   printf("{\"actual_nir_shapes\":%u,\"access_and_value_checks\":%u,\"merged_shapes\":%u,\"retained_shapes\":%u,\"callback_permitted_padded_read_shapes\":%u,\"strict_page_end_no_padding_shapes\":%u,\"native_execution\":false}\n", cases, byte_checks, merged, retained, overfetch_shapes, strict_tail_cases);
}
