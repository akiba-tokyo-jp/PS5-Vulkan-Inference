/* SPDX-License-Identifier: MIT
 * Downstream PS5 experiment; derived from Mesa's NIR builder conventions.
 * This file is the reviewable source of the corresponding optional patch.
 */
static bool
radv_nir_select_half_vector_before_f32(nir_builder *b, nir_instr *instr, void *data)
{
   (void)data;
   if (instr->type != nir_instr_type_alu)
      return false;
   nir_alu_instr *select = nir_instr_as_alu(instr);
   if (select->op != nir_op_bcsel || select->def.bit_size != 32)
      return false;

   nir_alu_instr *convert[2];
   for (unsigned i = 0; i < 2; i++) {
      nir_def *value = select->src[i + 1].src.ssa;
      if (nir_def_instr(value)->type != nir_instr_type_alu ||
          !list_is_singular(&value->uses))
         return false;
      convert[i] = nir_def_as_alu(value);
      if (convert[i]->op != nir_op_f2f32 || convert[i]->src[0].src.ssa->bit_size != 16)
         return false;
   }
   if (convert[0]->fp_math_ctrl != convert[1]->fp_math_ctrl)
      return false;

   b->cursor = nir_before_instr(instr);
   nir_def *condition = nir_ssa_for_alu_src(b, select, 0);
   nir_def *half_source[2];
   for (unsigned i = 0; i < 2; i++) {
      nir_def *channels[NIR_MAX_VEC_COMPONENTS];
      for (unsigned c = 0; c < select->def.num_components; c++) {
         unsigned selected = select->src[i + 1].swizzle[c];
         channels[c] = nir_channel(b, convert[i]->src[0].src.ssa,
                                   convert[i]->src[0].swizzle[selected]);
      }
      half_source[i] = nir_vec(b, channels, select->def.num_components);
   }
   nir_def *half = nir_bcsel(b, condition, half_source[0], half_source[1]);
   unsigned saved_controls = b->fp_math_ctrl;
   b->fp_math_ctrl = convert[0]->fp_math_ctrl;
   nir_def *result = nir_f2f32(b, half);
   b->fp_math_ctrl = saved_controls;
   nir_def_replace(&select->def, result);
   return true;
}
