/* SPDX-License-Identifier: MIT
 * ACO setup conventions derive from Mesa's MIT-licensed tests/helpers.cpp.
 * Synthetic block layouts here are independent of any application's format.
 */
#include "aco_ir.h"
#include "aco_builder.h"
#include "ac_binary.h"
#include "ac_gpu_info.h"
#include "ac_nir.h"
#include "nir/nir_builder.h"
#include "nir/nir_constant_expressions.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <vector>
using namespace aco;
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); exit(1); } } while (0)
#include "callbacks.h"

static nir_const_value eval(nir_def *d, unsigned c, const std::vector<uint32_t>& inputs)
{
   nir_instr *i = nir_def_instr(d);
   if (i->type == nir_instr_type_load_const) return nir_instr_as_load_const(i)->value[c];
   if (i->type == nir_instr_type_intrinsic) {
      auto *m = nir_instr_as_intrinsic(i);
      CHECK(m->intrinsic == nir_intrinsic_load_scalar_arg_amd || m->intrinsic == nir_intrinsic_load_vector_arg_amd);
      nir_const_value v = {}; v.u32 = inputs[nir_intrinsic_base(m) + c]; return v;
   }
   CHECK(i->type == nir_instr_type_alu);
   auto *a = nir_instr_as_alu(i);
   nir_const_value src[NIR_ALU_MAX_INPUTS][NIR_MAX_VEC_COMPONENTS] = {}, dst[NIR_MAX_VEC_COMPONENTS] = {};
   nir_const_value *ptr[NIR_ALU_MAX_INPUTS];
   unsigned bits = nir_alu_type_get_type_size(nir_op_infos[a->op].output_type) ? 0 : d->bit_size;
   for (unsigned s = 0; s < nir_op_infos[a->op].num_inputs; s++) {
      ptr[s] = src[s];
      if (!bits && !nir_alu_type_get_type_size(nir_op_infos[a->op].input_types[s])) bits = a->src[s].src.ssa->bit_size;
      for (unsigned j = 0; j < nir_ssa_alu_instr_src_components(a, s); j++)
         src[s][j] = eval(a->src[s].src.ssa, a->src[s].swizzle[j], inputs);
   }
   nir_eval_const_opcode(a->op, dst, NULL, d->num_components, bits ? bits : 32, ptr, 0);
   return dst[c];
}

static uint32_t bits(float f) { uint32_t u; memcpy(&u, &f, 4); return u; }
static float floating(uint32_t u) { float f; memcpy(&f, &u, 4); return f; }
static nir_def *result(nir_shader *shader)
{
   nir_foreach_function_impl(impl, shader) nir_foreach_block(block, impl) nir_foreach_instr(i, block)
      if (i->type == nir_instr_type_intrinsic && nir_instr_as_intrinsic(i)->intrinsic == nir_intrinsic_store_global_amd)
         return nir_instr_as_intrinsic(i)->src[0].ssa;
   CHECK(false); return NULL;
}

static unsigned numeric_cases;
static void numeric(nir_shader *shader, unsigned width, bool sign, unsigned length,
                    const std::vector<ac_arg>& scales, const std::vector<ac_arg>& packed,
                    const std::vector<ac_arg>& weights, unsigned arg_count)
{
   const uint32_t scale_cases[] = {0x3e000000, 0xbe000000, 0, 0x80000000, 0x7f800000, 0xff800000, 1, 0x80000001, 0x7fc00000};
   for (unsigned byte = 0; byte < 256; byte++) for (uint32_t scale : scale_cases) {
      std::vector<uint32_t> in(arg_count);
      for (unsigned j = 0; j < packed.size(); j++) in[packed[j].arg_index] = byte * 0x01010101u ^ (j * 0x11111111u);
      for (auto s : scales) in[s.arg_index] = scale;
      const float weight_values[] = {1, -1, 0.25f, 0};
      for (unsigned j = 0; j < length; j++) in[weights[j].arg_index] = bits(weight_values[j % 4]);
      volatile float sum = 0.0f;
      for (unsigned j = 0; j < length; j++) {
         unsigned per_word = 32 / width;
         unsigned raw = in[packed[j / per_word].arg_index] >> ((j % per_word) * width) & ((1u << width) - 1);
         int q = raw;
         if (sign && raw & (1u << (width - 1))) q -= 1u << width;
         volatile float scaled = float(q) * floating(scale);
         volatile float product = scaled * weight_values[j % 4];
         sum = sum + product;
      }
      uint32_t actual = eval(result(shader), 0, in).u32;
      CHECK(std::isnan(sum) ? std::isnan(floating(actual)) : actual == bits(sum));
      numeric_cases++;
   }
}

static void shape(unsigned width, bool sign, unsigned length, unsigned wave, bool optimized)
{
   nir_shader_compiler_options opts = {}; opts.has_bfe = true;
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &opts, "dynamic synthetic quantized block dot");
   b.fp_math_ctrl = nir_fp_preserve_sz_inf_nan | nir_fp_no_contract;
   b.shader->info.workgroup_size[0] = 64;
   b.shader->info.workgroup_size[1] = b.shader->info.workgroup_size[2] = 1;
   b.shader->info.min_subgroup_size = b.shader->info.max_subgroup_size = wave;
   ac_shader_args args = {};
   std::vector<ac_arg> scales(length / 8), packed((length * width) / 32), weights(length);
   std::vector<nir_def *> scale_defs, packed_defs, weight_defs;
   for (auto &s : scales) { ac_add_arg(&args, AC_ARG_SGPR, 1, AC_ARG_VALUE, &s); scale_defs.push_back(nir_load_scalar_arg_amd(&b, 1, .base=s.arg_index)); }
   for (auto &p : packed) { ac_add_arg(&args, AC_ARG_VGPR, 1, AC_ARG_VALUE, &p); packed_defs.push_back(nir_load_vector_arg_amd(&b, 1, .base=p.arg_index)); }
   for (auto &w : weights) { ac_add_arg(&args, AC_ARG_VGPR, 1, AC_ARG_VALUE, &w); weight_defs.push_back(nir_load_vector_arg_amd(&b, 1, .base=w.arg_index)); }
   nir_def *sum = nir_imm_float(&b, 0);
   for (unsigned j = 0; j < length; j++) {
      unsigned offset = j % (32 / width) * width;
      nir_def *q = sign ? nir_ibfe_imm(&b, packed_defs[j / (32 / width)], offset, width)
                        : nir_ubfe_imm(&b, packed_defs[j / (32 / width)], offset, width);
      nir_def *converted = sign ? nir_i2f32(&b, q) : nir_u2f32(&b, q);
      nir_def *scaled = nir_fmul(&b, converted, scale_defs[j / 8]);
      sum = nir_fadd(&b, sum, nir_fmul(&b, scaled, weight_defs[j]));
   }
   nir_store_global_amd(&b, sum, nir_imm_int64(&b, 0x10000), nir_imm_int(&b, 0), .write_mask=1, .align_mul=4);
   if (optimized) {
      for (unsigned pass = 0; pass < 4; pass++) {
         nir_opt_algebraic(b.shader); nir_opt_constant_folding(b.shader);
         nir_opt_cse(b.shader); nir_opt_dce(b.shader);
      }
   }
   numeric(b.shader, width, sign, length, scales, packed, weights, args.arg_count);
   radeon_info target = {}; target.gfx_level = GFX10_3; target.family = CHIP_NAVI21;
   ac_fill_compiler_info(&target, NULL, false);
   target.compiler_info.has_flat_scratch = false; target.compiler_info.has_accelerated_dot_product = false;
   target.compiler_info.has_cs_wave_id = false; target.compiler_info.has_ngg_per_prim_params = false;
   aco_compiler_options options = {}; options.compiler_info=&target.compiler_info; options.family=target.family; options.gfx_level=target.gfx_level;
   aco_shader_info info = {}; info.wave_size=wave; info.workgroup_size=64; info.hw_stage=AC_HW_COMPUTE_SHADER;
   ac_shader_config config = {};
   auto program = std::make_unique<Program>();
   select_program(program.get(), 1, &b.shader, &config, &options, &info, &args);
   CHECK(validate_ir(program.get())); CHECK(validate_cfg(program.get()));
   dominator_tree(program.get()); if (program->should_repair_ssa) repair_ssa(program.get());
   lower_phis(program.get()); optimize(program.get()); live_var_analysis(program.get());
   spill(program.get()); schedule_program(program.get());
   CHECK(validate_ir(program.get())); CHECK(validate_live_vars(program.get()));
   register_allocation(program.get()); CHECK(!validate_ra(program.get()));
   optimize_postRA(program.get()); ssa_elimination(program.get()); lower_to_hw_instr(program.get());
   lower_branches(program.get()); insert_waitcnt(program.get()); insert_NOPs(program.get()); form_hard_clauses(program.get());
   CHECK(validate_ir(program.get()));
   unsigned fma = 0, flat_scratch = 0;
   for (auto &block : program->blocks) for (auto &i : block.instructions) {
      fma += i->opcode == aco_opcode::v_fma_f32 || i->opcode == aco_opcode::v_fmac_f32 || i->opcode == aco_opcode::v_fma_mix_f32;
      flat_scratch += i->isScratch();
   }
   CHECK(fma == 0 && flat_scratch == 0);
   std::vector<uint32_t> code; unsigned bytes = emit_program(program.get(), code);
   CHECK(bytes && config.spilled_vgprs == 0);
   printf("{\"width\":%u,\"signed\":%s,\"length\":%u,\"wave\":%u,\"nir_optimized\":%s,\"vgprs\":%u,\"sgprs\":%u,\"scratch\":%u,\"code_bytes\":%u,\"fma\":%u,\"flat_scratch\":%u}\n", width, sign?"true":"false", length, wave, optimized?"true":"false", config.num_vgprs, config.num_sgprs, config.scratch_bytes_per_wave, bytes, fma, flat_scratch);
   fflush(stdout); ralloc_free(b.shader);
}

int main()
{
   init(); glsl_type_singleton_init_or_ref();
   for (unsigned width : {4u, 8u}) for (bool sign : {false, true})
      for (unsigned length : {8u, 32u, 64u}) for (unsigned wave : {32u, 64u})
         for (bool opt : {false, true}) shape(width, sign, length, wave, opt);
   printf("{\"dynamic_full_shape_arms\":48,\"strict_cpu_numeric_cases\":%u,\"actual_nir_to_aco_encoding\":true,\"native_execution\":false}\n", numeric_cases);
   glsl_type_singleton_decref();
}
