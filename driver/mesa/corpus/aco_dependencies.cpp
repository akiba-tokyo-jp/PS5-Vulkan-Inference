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
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "check failed %d: %s\n", __LINE__, #x); exit(1); } } while (0)

/* Evaluate the actual pre-RA graph, including mutable buffer operations. This
 * tests scheduling preservation on deterministic CPU memory; it is not GPU execution. */
static std::vector<uint32_t> evaluate(Program *p)
{
   std::vector<uint32_t> values(p->peekAllocationId() + 1), memory(512), sink;
   for (unsigned i = 0; i < memory.size(); i++) {
      float value = float(i % 17) * 0.125f;
      memcpy(&memory[i], &value, 4);
   }
   auto read = [&](Operand o) { return o.isTemp() ? values[o.tempId()] : o.constantValue(); };
   for (auto &bb : p->blocks) for (auto &i : bb.instructions) {
      if (i->opcode == aco_opcode::p_startpgm) continue;
      if (i->isMUBUF()) {
         unsigned index = (read(i->operands[1]) + i->mubuf().offset) / 4 % memory.size();
         if (i->definitions.size()) values[i->definitions[0].tempId()] = memory[index];
         else memory[index] = read(i->operands[3]);
      } else if (i->opcode == aco_opcode::v_and_b32) {
         values[i->definitions[0].tempId()] = read(i->operands[0]) & read(i->operands[1]);
      } else if (i->opcode == aco_opcode::v_add_f32) {
         uint32_t av = read(i->operands[0]), bv = read(i->operands[1]), cv;
         float a, b, c; memcpy(&a, &av, 4); memcpy(&b, &bv, 4); c = a + b; memcpy(&cv, &c, 4);
         values[i->definitions[0].tempId()] = cv;
      } else if (i->opcode == aco_opcode::p_unit_test) sink.push_back(read(i->operands[0]));
      else CHECK(i->opcode == aco_opcode::p_logical_start || i->opcode == aco_opcode::p_logical_end ||
                 i->opcode == aco_opcode::p_branch || i->opcode == aco_opcode::s_endpgm);
   }
   sink.insert(sink.end(), memory.begin(), memory.end());
   return sink;
}

static void resource_case(unsigned wave, unsigned pressure, bool scheduled, unsigned shape)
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
   Temp dependent = address;
   for (unsigned i = 0; i < pressure; i++) {
      auto load = bld.mubuf(aco_opcode::buffer_load_dword, bld.def(v1), resource,
                           shape == 1 ? dependent : address, Operand::zero(), i * 4, false);
      load->mubuf().sync = memory_sync_info(storage_buffer, shape == 3 ? semantic_volatile : semantic_can_reorder);
      loaded.push_back(load);
      if (shape == 1)
         dependent = bld.vop2(aco_opcode::v_and_b32, bld.def(v1), Operand::c32(252), Temp(load));
      if (shape == 2 && i % 2)
         loaded.back() = bld.vop2(aco_opcode::v_add_f32, bld.def(v1), loaded[i], loaded[i - 1]);
      if (shape == 3) {
         auto store = bld.mubuf(aco_opcode::buffer_store_dword, resource, address,
                                Operand::zero(), loaded[i], (i + 1) * 4, false);
         store->mubuf().sync = memory_sync_info(storage_buffer, semantic_volatile);
      }
   }
   if (shape == 4) {
      bld.pseudo(aco_opcode::p_logical_end);
      bld.branch(aco_opcode::p_branch)->branch().target[0] = 1;
      program->blocks[0].linear_succs.push_back(1);
      program->blocks[0].logical_succs.push_back(1);
      Block *next = program->create_and_insert_block();
      next->kind = block_kind_top_level | block_kind_uniform;
      next->linear_preds.push_back(0); next->logical_preds.push_back(0);
      bld.reset(next);
      bld.pseudo(aco_opcode::p_logical_start);
   }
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
   auto oracle = evaluate(program.get());
   spill(program.get());
   if (scheduled)
      schedule_program(program.get());
   CHECK(validate_ir(program.get()));
   CHECK(validate_live_vars(program.get()));
   CHECK(oracle == evaluate(program.get()));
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
   CHECK(config.spilled_vgprs == 0 && config.scratch_bytes_per_wave == 0);
   printf("{\"shape\":%u,\"oracle_equivalent\":true,\"wave\":%u,\"pressure\":%u,\"scheduled\":%s,\"input_vgpr_demand\":%u,\"vgprs\":%u,\"sgprs\":%u,\"spilled_vgprs\":%u,\"scratch_bytes_per_wave\":%u,\"waves\":%u,\"code_bytes\":%u,\"buffer_ops\":%u,\"waitcnt\":%u}\n",
          shape, wave, pressure, scheduled ? "true" : "false", before_vgpr, config.num_vgprs,
          config.num_sgprs, config.spilled_vgprs, config.scratch_bytes_per_wave,
          program->num_waves, bytes, buffer_ops, waitcnt);
   fflush(stdout);
}

int main()
{
   init();
   for (unsigned wave : {32u, 64u})
      for (unsigned pressure : {8u, 32u, 96u})
         for (unsigned shape = 0; shape < 5; shape++)
            for (bool scheduled : {false, true}) resource_case(wave, pressure, scheduled, shape);
   return 0;
}
