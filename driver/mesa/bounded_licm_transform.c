/* SPDX-License-Identifier: MIT
 * Conservative optional alternative to H3's general pure-ALU speculation.
 */
static bool
radv_nir_bounded_licm_filter(nir_instr *instr, nir_loop *loop, bool dominates_exit)
{
   (void)loop;
   if (instr->type == nir_instr_type_alu) {
      nir_alu_instr *alu = nir_instr_as_alu(instr);
      if (alu->def.num_components != 1 ||
          (alu->def.bit_size != 32 && alu->def.bit_size != 64))
         return false;
      /* Bound speculation to cheap scalar integer addressing operations.
       * In particular do not extend vector/FP/division live ranges merely
       * because their inputs happen to be invariant. */
      switch (alu->op) {
      case nir_op_iadd:
      case nir_op_imul:
      case nir_op_iand:
      case nir_op_ior:
      case nir_op_ixor:
      case nir_op_ishl:
      case nir_op_ishr:
      case nir_op_ushr:
      case nir_op_u2u64:
      case nir_op_i2i64:
         return true;
      default:
         return false;
      }
   }
   if (instr->type != nir_instr_type_intrinsic)
      return false;
   nir_intrinsic_instr *intrin = nir_instr_as_intrinsic(instr);
   if (!nir_intrinsic_has_access(intrin) || intrin->def.num_components != 1 ||
       intrin->def.bit_size > 64)
      return false;
   const unsigned required = ACCESS_NON_WRITEABLE | ACCESS_SMEM_AMD;
   const unsigned access = nir_intrinsic_access(intrin);
   return (access & required) == required &&
          (dominates_exit || (access & ACCESS_CAN_SPECULATE));
}
