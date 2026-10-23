/* Copyright (c) 2020 Valve Corporation
 * SPDX-License-Identifier: MIT
 * Setup conventions derive from Mesa's ACO tests/helpers.cpp; this standalone
 * fixture never loads an executable, Vulkan device, GPU or driver.
 */
#include "aco_ir.h"
#include "aco_builder.h"
#include "ac_binary.h"
#include "ac_gpu_info.h"
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <vector>

using namespace aco;
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); abort(); } } while (0)

static void resource_case(unsigned wave, unsigned pressure, bool scheduled)
{
   radeon_info target = {};
   target.gfx_level = GFX10_3;
   target.family = CHIP_NAVI21;
   ac_fill_compiler_info(&target, NULL, false);
   /* Keep the established PS5 exclusions; this is the compiler compatibility
    * model, not a new measurement of physical console topology. */
   target.compiler_info.has_flat_scratch = false;
   target.compiler_info.has_accelerated_dot_product = false;
   target.compiler_info.has_cs_wave_id = false;
   target.compiler_info.has_ngg_per_prim_params = false;
   aco_compiler_options options = {};
   options.compiler_info = &target.compiler_info;
   options.family = target.family;
   options.gfx_level = target.gfx_level;
   aco_shader_info info = {};
   info.wave_size = wave;
   info.workgroup_size = 64;
   ac_shader_config config = {};
   auto program = std::make_unique<Program>();
   init_program(program.get(), compute_cs, &info, &options, &config);
   program->workgroup_size = 64;
   calc_min_waves(program.get());
   CHECK(program->dev.mubuf_scratch);
   Block *block = program->create_and_insert_block();
   block->kind = block_kind_top_level | block_kind_uniform;
   Builder bld(program.get(), block);
   Temp address = bld.tmp(v1), resource = bld.tmp(s4), scratch = bld.tmp(s1), scratch_base = bld.tmp(s2);
   aco_ptr<Instruction> start{create_instruction(aco_opcode::p_startpgm, Format::PSEUDO, 0, 4)};
   start->definitions[0] = Definition(address, PhysReg(256));
   start->definitions[1] = Definition(resource, PhysReg(0));
   start->definitions[2] = Definition(scratch, PhysReg(4));
   start->definitions[3] = Definition(scratch_base, PhysReg(6));
   bld.insert(std::move(start));
   program->private_segment_buffers.push_back(scratch_base);
   program->scratch_offsets.push_back(scratch);
   bld.pseudo(aco_opcode::p_logical_start);
   std::vector<Temp> loaded;
   for (unsigned i = 0; i < pressure; i++)
      loaded.push_back(bld.mubuf(aco_opcode::buffer_load_dword, bld.def(v1), resource,
                                address, Operand::zero(), i * 4, false));
   Temp sum = address;
   for (unsigned i = 0; i < pressure; i++)
      sum = bld.vop2(aco_opcode::v_add_f32, bld.def(v1), loaded[i], sum);
   bld.pseudo(aco_opcode::p_unit_test, sum);
   bld.pseudo(aco_opcode::p_logical_end);
   bld.sopp(aco_opcode::s_endpgm);
   CHECK(validate_ir(program.get()));
   dominator_tree(program.get());
   live_var_analysis(program.get());
   unsigned before_vgpr = program->max_reg_demand.vgpr;
   spill(program.get());
   if (scheduled)
      schedule_program(program.get());
   CHECK(validate_ir(program.get()));
   CHECK(validate_live_vars(program.get()));
   register_allocation(program.get());
   CHECK(!validate_ra(program.get()));
   optimize_postRA(program.get());
   ssa_elimination(program.get());
   lower_to_hw_instr(program.get());
   lower_branches(program.get());
   insert_waitcnt(program.get());
   insert_NOPs(program.get());
   form_hard_clauses(program.get());
   CHECK(validate_ir(program.get()));
   unsigned flat_scratch = 0, buffer_ops = 0, waitcnt = 0;
   for (auto &bb : program->blocks)
      for (auto &instr : bb.instructions) {
         flat_scratch += instr->isScratch();
         buffer_ops += instr->isMUBUF();
         waitcnt += instr->opcode == aco_opcode::s_waitcnt;
      }
   CHECK(flat_scratch == 0);
   /* The test-only sink keeps values live through allocation, then is removed
    * before encoding; it has no hardware opcode and is never executable. */
   for (auto &bb : program->blocks)
      bb.instructions.erase(std::remove_if(bb.instructions.begin(), bb.instructions.end(),
         [](const aco_ptr<Instruction> &instr) { return instr->opcode == aco_opcode::p_unit_test; }), bb.instructions.end());
   std::vector<uint32_t> code;
   unsigned bytes = emit_program(program.get(), code);
   CHECK(bytes > 0 && code.size() > 0);
   CHECK((config.spilled_vgprs > 0) == (pressure > 256));
   CHECK((config.scratch_bytes_per_wave > 0) == (pressure > 256));
   printf("{\"wave\":%u,\"pressure\":%u,\"scheduled\":%s,\"input_vgpr_demand\":%u,\"vgprs\":%u,\"sgprs\":%u,\"spilled_vgprs\":%u,\"scratch_bytes_per_wave\":%u,\"waves\":%u,\"code_bytes\":%u,\"buffer_ops\":%u,\"waitcnt\":%u}\n",
          wave, pressure, scheduled ? "true" : "false", before_vgpr, config.num_vgprs,
          config.num_sgprs, config.spilled_vgprs, config.scratch_bytes_per_wave,
          program->num_waves, bytes, buffer_ops, waitcnt);
   fflush(stdout);
}

int main()
{
   init();
   for (unsigned wave : {32u, 64u})
      for (unsigned pressure : {8u, 64u, 192u, 320u})
         for (bool scheduled : {false, true}) resource_case(wave, pressure, scheduled);
   return 0;
}
