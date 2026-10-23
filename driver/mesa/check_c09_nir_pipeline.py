#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run actual public ACO NIR compilation with isolated control/C09 objects."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from build_checks import require
from host_nir import compile_and_run, pinned_text, source_function, _run
from prepare_recompute_patch import NAME, REL, HEADER_REL, render

HERE = Path(__file__).resolve().parent
EXPECTED_PATCH = '0c37d38250421aca783d35df662340258aeb12dd78364e87af40b71d9ec571a8'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def host_fixture(runtime, *args, **kwargs):
    # The real interface's post-assembly statistics pull in zlib's crc32.
    # Scope its already-installed runtime directory to this child process tree.
    saved = os.environ.get('PATH', '')
    try:
        os.environ['PATH'] = str(runtime) + os.pathsep + saved
        return compile_and_run(*args, **kwargs)
    finally:
        os.environ['PATH'] = saved


OBSERVER = '''#include "aco_ir.h"
#define ps5_bounded_recompute pc_c09_exact_body
#include "aco_ps5_bounded_recompute.h"
#undef ps5_bounded_recompute
extern "C" {
unsigned pc_c09_calls, pc_c09_changed, pc_c09_demand, pc_c09_limit, pc_c09_blocks;
}
namespace aco {
static unsigned ps5_bounded_recompute(Program *p, bool duplicate, unsigned limit = 64)
{
   pc_c09_calls++;
   pc_c09_demand = p->max_reg_demand.vgpr;
   pc_c09_limit = p->dev.vgpr_limit;
   pc_c09_blocks = p->blocks.size();
   unsigned changed = pc_c09_exact_body(p, duplicate, limit);
   pc_c09_changed += changed;
   return changed;
}
}
'''

SIMPLE = '''static void simple_case(unsigned shape, unsigned wave)
{
   nir_shader_compiler_options opts = {};
   nir_builder b = nir_builder_init_simple_shader(MESA_SHADER_COMPUTE, &opts, "small integer pipeline input");
   b.shader->info.workgroup_size[0] = 64;
   b.shader->info.workgroup_size[1] = b.shader->info.workgroup_size[2] = 1;
   b.shader->info.min_subgroup_size = b.shader->info.max_subgroup_size = wave;
   ac_shader_args args = {}; ac_arg input;
   ac_add_arg(&args, AC_ARG_VGPR, 1, AC_ARG_VALUE, &input);
   nir_def *value = nir_load_vector_arg_amd(&b, 1, .base=input.arg_index);
   value = shape == 1 ? nir_ixor(&b, value, nir_imm_int(&b, 0x12345678)) :
      nir_iadd_imm(&b, nir_ushr_imm(&b, value, 5), 17);
   nir_store_global_amd(&b, value, nir_imm_int64(&b, 0x10000), nir_imm_int(&b, 0), .write_mask=1, .align_mul=4);
   for (unsigned seed = 0; seed < 64; seed++) {
      uint32_t v = seed * 0x01010101u;
      std::vector<uint32_t> inputs(args.arg_count); inputs[input.arg_index] = v;
      CHECK(eval(result(b.shader), 0, inputs).u32 == (shape == 1 ? (v ^ 0x12345678u) : ((v >> 5) + 17)));
      numeric_cases++;
   }
   radeon_info target = {}; target.gfx_level=GFX10_3; target.family=CHIP_NAVI21;
   ac_fill_compiler_info(&target, NULL, false);
   target.compiler_info.has_flat_scratch=false; target.compiler_info.has_accelerated_dot_product=false;
   target.compiler_info.has_cs_wave_id=false; target.compiler_info.has_ngg_per_prim_params=false;
   aco_compiler_options options = {}; options.compiler_info=&target.compiler_info;
   options.family=target.family; options.gfx_level=target.gfx_level;
   aco_shader_info info = {}; info.wave_size=wave; info.workgroup_size=64; info.hw_stage=AC_HW_COMPUTE_SHADER;
   auto capture = compile_pipeline(b.shader, options, info, args);
   print_capture(capture, shape, 32, false, 1, wave, false);
   fflush(stdout); ralloc_free(b.shader);
}

'''


def fixture_source():
    text = (HERE / 'corpus/dynamic_quantized.cpp').read_text()
    text = text.replace('#include "callbacks.h"', '#include "callbacks.h"\n#include "nir_pipeline_capture.h"')
    start = text.index('   ac_shader_config config = {};')
    end = text.index('   fflush(stdout); ralloc_free(b.shader);', start)
    text = text[:start] + '''   auto capture = compile_pipeline(b.shader, options, info, args);
   print_capture(capture, 0, width, sign, length, wave, optimized);
''' + text[end:]
    text = text.replace('int main()\n', SIMPLE + 'int main()\n')
    text = text.replace('   init(); glsl_type_singleton_init_or_ref();',
        '   init(); debug_flags |= DEBUG_VALIDATE_IR | DEBUG_VALIDATE_RA | DEBUG_VALIDATE_LIVE_VARS; glsl_type_singleton_init_or_ref();')
    text = text.replace('   printf("{\\"dynamic_full_shape_arms',
        '   for (unsigned shape : {1u, 2u}) for (unsigned wave : {32u, 64u}) simple_case(shape, wave);\n   printf("{\\"dynamic_full_shape_arms')
    return text


def run(args):
    source, host, native, aco, out = (getattr(args, name).resolve() for name in
        ['mesa_source', 'host_build', 'native_build', 'aco_build', 'out'])
    require(not out.exists(), 'Use a fresh private output directory')
    out.mkdir(parents=True)
    patch = HERE / 'patches' / NAME
    require(sha(patch) == EXPECTED_PATCH and patch.read_text() == render(source), 'Wrong C09 source patch')
    pinned = pinned_text(source, REL)
    overlay = out / 'overlay'
    path = overlay / REL
    path.parent.mkdir(parents=True)
    path.write_text(pinned, encoding='utf-8', newline='')
    repo = HERE.parents[1]
    _run(['git', 'apply', '--directory', overlay.relative_to(repo).as_posix(), str(patch)], repo, out/'apply.private.log')
    require((overlay/HEADER_REL).read_text() == (HERE/'corpus/bounded_recompute.h').read_text(), 'Helper differs')
    baseline = json.loads((aco / 'aco_interface.inputs.json').read_text())['command']
    runtime = Path(baseline[0]).parent
    require((runtime/'zlib1.dll').is_file(), 'Configured host zlib runtime is missing')
    used_objects = sorted(p for p in aco.glob('*.obj') if p.stem not in {'aco_interface','ac_gpu_info'})
    immutable = {str(p): sha(p) for p in used_objects + [aco/'aco_interface.obj']}
    common = pinned_text(source, 'src/amd/common/nir/ac_nir.c')
    callbacks = ''.join(source_function(common, name) for name in
        ['ac_nir_op_supports_packed_math_16bit','ac_nir_lower_phis_to_scalar_cb'])
    includes = [source/'include', host/'include', source/'src', host/'src',
        source/'src/compiler', host/'src/compiler', source/'src/compiler/nir', host/'src/compiler/nir',
        source/'src/util', host/'src/util', source/'src/amd', source/'src/amd/compiler', source/'src/amd/common', source/'src/amd/common/nir',
        native/'src/amd/compiler', native/'src/amd/common', native/'src/amd']
    records, commands = {}, {}
    for variant in ['control', 'candidate', 'observer']:
        obj = out / (variant + '-interface.obj')
        command = baseline.copy()
        for flag, value in [('-c', path),('-o', obj),('-MF',out/(variant+'.d'))]:
            command[command.index(flag)+1] = str(value)
        command += ['-I'+str(p) for p in includes]
        if variant != 'control':
            command += ['-DRADV_PS5_EXPERIMENT_BOUNDED_RECOMPUTE=1', '-DRADV_PS5_EXPERIMENT_RECOMPUTE_TWO_USES=1']
        if variant == 'observer':
            observer = out/'observer.h'
            observer.write_text(OBSERVER)
            command += ['-include',str(observer),'-I'+str(path.parent)]
        commands[variant] = command
        (out/'commands.private.json').write_text(json.dumps(commands,indent=2)+'\n')
        _run(command, host, out/(variant+'-compile.private.log'))
        fixture_out = out / variant
        result = host_fixture(runtime, host, fixture_out, fixture_source(),
            {'callbacks.h':callbacks,'nir_pipeline_capture.h':(HERE/'corpus/nir_pipeline_capture.h').read_text()},
            extra_objects=used_objects+[obj], cpp=True, includes=includes,
            cflags=['-DPC_C09_OBSERVER='+str(int(variant=='observer')),
                    '-DPC_OUTPUT_DIR="'+fixture_out.as_posix()+'"'])
        rows = [json.loads(line) for line in result.decode().splitlines() if line.strip()]
        for row in rows[:-1]:
            for suffix,key in [('bin','encoding_sha256'),('ir.txt','ir_sha256')]:
                row[key] = sha(fixture_out/('case-'+str(row['case'])+'.'+suffix))
        records[variant] = dict(summary=rows[-1],records=rows[:-1],interface_object_sha256=sha(obj))
    keys = ['case','shape','width','signed','length','wave','nir_optimized','vgprs','sgprs','spilled_vgprs',
        'spilled_sgprs','scratch','code_bytes','exec_bytes','encoding_sha256','ir_sha256']
    for rowset in records.values(): require(len(rowset['records']) == 52, 'Wrong whole-pipeline case count')
    for a,b,c in zip(*(records[k]['records'] for k in ['control','candidate','observer'])):
        require(all(a[k]==b[k]==c[k] for k in keys), 'Whole-pipeline output differs')
        require(c['hook_calls']==1 and c['transformed_values']==0, 'Unexpected candidate/observer outcome')
    require(immutable=={str(p):sha(p) for p in used_objects+[aco/'aco_interface.obj']}, 'Host inputs changed')
    summary=dict(actual_public_entry_arms=156,unique_nir_shapes=52,control_candidate_pairs=52,
        observer_equivalence_pairs=52,nir_cpu_numeric_comparisons_per_variant=records['control']['summary']['strict_cpu_numeric_cases'],
        transformed_values=0,observer_hook_calls=52,identical_encoding_and_ir_pairs=52,identical_resources_pairs=52,
        original_host_objects_unchanged=True,runtime_patch_sha256=EXPECTED_PATCH,native_execution=False)
    (out/'commands.private.json').write_text(json.dumps(commands,indent=2)+'\n')
    result=dict(summary=summary,records=records,input_objects_sha256=immutable,
        interface_source_sha256=sha(path),helper_sha256=sha(overlay/HEADER_REL),patch_sha256=sha(patch),
        fixture_sha256=hashlib.sha256(fixture_source().encode()).hexdigest(),
        compiler_sha256=sha(baseline[0]),runtime_dependencies_sha256={'zlib1.dll':sha(runtime/'zlib1.dll')},
        observer_scope='Host-only wrapper renames the exact unchanged helper body to count calls/changes and capture demand/limit/blocks; exact candidate object also runs separately.')
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source','host-build','native-build','aco-build','out']:
        p.add_argument('--'+name,type=Path,required=True)
    run(p.parse_args())
