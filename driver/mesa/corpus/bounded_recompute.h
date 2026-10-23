/* SPDX-License-Identifier: MIT */
#ifndef ACO_PS5_BOUNDED_RECOMPUTE_H
#define ACO_PS5_BOUNDED_RECOMPUTE_H
#include "aco_ir.h"
#include <array>
#include <vector>

namespace aco {
/* Experimental, explicitly bounded pre-RA candidate. Only lane-local integer
 * XORs of stable entry inputs and constants may be sunk/recomputed. No loads,
 * floating arithmetic, execution-mask changes or cross-block motion. */
static unsigned ps5_bounded_recompute(Program *p, bool duplicate, unsigned limit = 64)
{
   if (!(p->stage == compute_cs) || p->gfx_level != GFX10_3 || p->blocks.size() != 1 ||
       p->max_reg_demand.vgpr <= p->dev.vgpr_limit || !limit || limit > 64 ||
       p->blocks[0].instructions.size() > 4096 || p->peekAllocationId() > 8192)
      return 0;
   auto &block = p->blocks[0];
   unsigned ids = p->peekAllocationId();
   std::vector<bool> stable(ids + 1);
   std::vector<unsigned> uses(ids + 1);
   std::vector<unsigned> last_use(ids + 1);
   unsigned position = 0;
   for (auto &i : block.instructions) {
      if (i->writes_exec()) return 0;
      bool pseudo = i->opcode == aco_opcode::p_startpgm || i->opcode == aco_opcode::p_logical_start ||
         i->opcode == aco_opcode::p_logical_end || i->opcode == aco_opcode::p_unit_test ||
         i->opcode == aco_opcode::p_extract_vector || i->opcode == aco_opcode::p_parallelcopy;
      if (!(pseudo || i->isVALU() || i->isMUBUF() || i->isSMEM() || i->isSOP2() ||
            i->opcode == aco_opcode::s_endpgm || i->opcode == aco_opcode::s_mov_b32 ||
            i->opcode == aco_opcode::s_mov_b64)) return 0;
      for (auto &o : i->operands) if (o.isTemp()) {
         /* Constrained consumers require separate allocator qualification.
          * Even changing other live ranges can alter their allocation. */
         if (o.isFixed() || o.isPrecolored() || o.isVectorAligned()) return 0;
         uses[o.tempId()]++; last_use[o.tempId()] = position;
      }
      if (i->opcode == aco_opcode::p_startpgm)
         for (auto &d : i->definitions) stable[d.tempId()] = true;
      if ((i->opcode == aco_opcode::p_extract_vector || i->opcode == aco_opcode::p_parallelcopy) &&
          i->definitions.size() == 1 && i->operands.size() && i->operands[0].isTemp() &&
          stable[i->operands[0].tempId()]) {
         bool constant_tail = true;
         for (unsigned j = 1; j < i->operands.size(); j++) constant_tail &= i->operands[j].isConstant();
         if (constant_tail) stable[i->definitions[0].tempId()] = true;
      }
      position++;
   }
   struct Plan { bool active = false; std::array<Operand, 2> operands; Definition definition; };
   std::vector<Plan> plans(ids + 1);
   unsigned selected = 0;
   position = 0;
   for (auto &i : block.instructions) {
      unsigned at = position++;
      if (selected == limit) break;
      if (i->opcode != aco_opcode::v_xor_b32 || i->format != Format::VOP2 ||
          i->definitions.size() != 1 || i->operands.size() != 2 ||
          i->definitions[0].isFixed() || i->definitions[0].isNoCSE() || i->definitions[0].regClass() != v1 ||
          !i->operands[0].isConstant() || !i->operands[1].isTemp() ||
          i->operands[1].regClass() != v1 || !stable[i->operands[1].tempId()]) continue;
      unsigned id = i->definitions[0].tempId();
      if (!uses[id] || uses[id] > (duplicate ? 2u : 1u)) continue;
      /* Never lengthen an input's live range. Require a nontrivial interval;
       * duplicated instructions are admitted only in the over-limit regime. */
      if (last_use[i->operands[1].tempId()] <= last_use[id] || last_use[id] <= at + 32) continue;
      plans[id].active = true;
      plans[id].operands = {i->operands[0], i->operands[1]};
      plans[id].definition = i->definitions[0];
      selected++;
   }
   if (!selected) return 0;
   std::vector<aco_ptr<Instruction>> rewritten;
   rewritten.reserve(block.instructions.size() + selected);
   for (auto &i : block.instructions) {
      if (i->definitions.size() == 1 && i->definitions[0].tempId() <= ids &&
          plans[i->definitions[0].tempId()].active) continue;
      for (auto &o : i->operands) {
         if (!o.isTemp() || o.tempId() > ids || !plans[o.tempId()].active) continue;
         auto &plan = plans[o.tempId()];
         Temp tmp = p->allocateTmp(v1);
         aco_ptr<Instruction> clone{create_instruction(aco_opcode::v_xor_b32, Format::VOP2, 2, 1)};
         clone->operands[0] = plan.operands[0]; clone->operands[1] = plan.operands[1];
         clone->definitions[0] = plan.definition; clone->definitions[0].setTemp(tmp);
         rewritten.push_back(std::move(clone));
         /* Replace only the SSA value. Consumer register constraints and
          * alignment annotations are independent of the temporary identity. */
         o.setTemp(tmp);
      }
      rewritten.push_back(std::move(i));
   }
   block.instructions = std::move(rewritten);
   return selected;
}
} /* namespace aco */
#endif
