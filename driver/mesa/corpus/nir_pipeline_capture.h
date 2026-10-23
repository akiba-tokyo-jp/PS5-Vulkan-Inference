/* SPDX-License-Identifier: MIT
 * CPU-only capture of the real public ACO compiler entry. Encoded GPU bytes
 * are written as data and are never loaded or executed. */
#include "aco_interface.h"
#include <fstream>
#include <string>

#if PC_C09_OBSERVER
extern "C" unsigned pc_c09_calls, pc_c09_changed, pc_c09_demand, pc_c09_limit, pc_c09_blocks;
#endif

struct PipelineCapture {
   ac_shader_config config = {};
   std::vector<uint32_t> code;
   std::string ir;
   unsigned exec_bytes = 0, case_index = 0;
   unsigned calls = 0, changed = 0, demand = 0, limit = 0, blocks = 0;
};

static void capture_binary(void **priv, const ac_shader_config *config,
   const char *ir, unsigned ir_size, const char *, unsigned, amd_stats *,
   uint32_t exec_size, const uint32_t *code, uint32_t code_dw,
   const aco_symbol *, unsigned, const ac_shader_debug_info *, unsigned)
{
   auto *capture = static_cast<PipelineCapture *>(*priv);
   capture->config = *config;
   capture->code.assign(code, code + code_dw);
   capture->ir.assign(ir, ir_size);
   capture->exec_bytes = exec_size;
}

static PipelineCapture compile_pipeline(nir_shader *shader, aco_compiler_options options,
   const aco_shader_info &info, const ac_shader_args &args)
{
   static unsigned next_case;
   PipelineCapture capture;
   capture.case_index = next_case++;
   options.record_ir = true;
   options.record_stats = true;
#if PC_C09_OBSERVER
   pc_c09_calls = pc_c09_changed = pc_c09_demand = pc_c09_limit = pc_c09_blocks = 0;
#endif
   void *priv = &capture;
   aco_compile_shader(&options, &info, 1, &shader, &args, capture_binary, &priv);
   CHECK(priv == &capture && capture.code.size() && capture.exec_bytes && capture.ir.size());
   CHECK(capture.config.spilled_vgprs == 0 && capture.config.spilled_sgprs == 0);
   CHECK(capture.config.scratch_bytes_per_wave == 0);
#if PC_C09_OBSERVER
   capture.calls = pc_c09_calls; capture.changed = pc_c09_changed;
   capture.demand = pc_c09_demand; capture.limit = pc_c09_limit; capture.blocks = pc_c09_blocks;
#endif
   std::string prefix = std::string(PC_OUTPUT_DIR) + "/case-" + std::to_string(capture.case_index);
   std::ofstream binary(prefix + ".bin", std::ios::binary);
   binary.write(reinterpret_cast<const char *>(capture.code.data()), capture.code.size() * 4);
   CHECK(binary.good());
   std::ofstream text(prefix + ".ir.txt", std::ios::binary);
   text.write(capture.ir.data(), capture.ir.size());
   CHECK(text.good());
   return capture;
}

static void print_capture(const PipelineCapture &c, unsigned shape, unsigned width, bool sign,
   unsigned length, unsigned wave, bool optimized)
{
   printf("{\"case\":%u,\"shape\":%u,\"width\":%u,\"signed\":%s,\"length\":%u,\"wave\":%u,\"nir_optimized\":%s,\"vgprs\":%u,\"sgprs\":%u,\"spilled_vgprs\":%u,\"spilled_sgprs\":%u,\"scratch\":%u,\"code_bytes\":%zu,\"exec_bytes\":%u,\"hook_calls\":%u,\"transformed_values\":%u,\"hook_demand\":%u,\"hook_limit\":%u,\"hook_blocks\":%u}\n",
      c.case_index, shape, width, sign ? "true" : "false", length, wave, optimized ? "true" : "false",
      c.config.num_vgprs, c.config.num_sgprs, c.config.spilled_vgprs, c.config.spilled_sgprs,
      c.config.scratch_bytes_per_wave, c.code.size() * 4, c.exec_bytes,
      c.calls, c.changed, c.demand, c.limit, c.blocks);
}
