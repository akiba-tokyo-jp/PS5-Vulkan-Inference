#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate and validate explicit float-control SPIR-V variants offline."""
import argparse, hashlib, json, re, struct, subprocess
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--workspace',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(); a.out.mkdir(exist_ok=False)
tools=a.workspace/'toolchain/msys-clang64/clang64/bin'
shader=Path(__file__).resolve().parent.parent/'hardware_optimization/numeric.comp'
def run(command):
    result=subprocess.run(list(map(str,command)),capture_output=True)
    assert result.returncode==0,result.stderr.decode()
    return result.stdout.decode()
run([a.workspace/'toolchain/glslang-16.6.0/bin/glslang.exe','-V','--target-env','vulkan1.1',shader,'-o',a.out/'base.spv'])
assembly=run([tools/'spirv-dis.exe',a.out/'base.spv'])
entry=re.search(r'OpEntryPoint GLCompute (%\w+)',assembly)[1]
headers=['/* SPDX-License-Identifier: GPL-3.0-or-later */']
records=[]; descriptions=[]
for half in (False,True):
    for flush in (False,True):
        for rtz in (False,True):
            index=len(records); name=('joint16_32' if half else 'f32')+('_ftz' if flush else '_preserve')+('_rtz' if rtz else '_rte')
            caps=['DenormFlushToZero' if flush else 'DenormPreserve','RoundingModeRTZ' if rtz else 'RoundingModeRTE','SignedZeroInfNanPreserve']
            text=assembly.replace('OpCapability Shader','OpCapability Shader\n'+''.join('OpCapability '+cap+'\n' for cap in caps)+'OpExtension "SPV_KHR_float_controls"')
            modes=''.join('OpExecutionMode '+entry+' '+cap+' '+str(width)+'\n' for width in ((16,32) if half else (32,)) for cap in caps)
            text=re.sub(r'(OpExecutionMode '+re.escape(entry)+r' LocalSize[^\n]*\n)',r'\g<1>'+modes,text)
            source=a.out/(name+'.spvasm'); source.write_text(text)
            binary=a.out/(name+'.spv')
            run([tools/'spirv-as.exe','--target-env','vulkan1.1',source,'-o',binary])
            run([tools/'spirv-val.exe','--target-env','vulkan1.1',binary])
            data=binary.read_bytes(); words=struct.unpack('<'+'I'*(len(data)//4),data)
            symbol='reval_float_spv_'+str(index)
            headers.append('static const uint32_t '+symbol+'[]={'+','.join(hex(v) for v in words)+'};')
            records.append(dict(name=name,half=half,flush=flush,rtz=rtz,sha256=hashlib.sha256(data).hexdigest()))
            descriptions.append('{"'+name+'",'+symbol+',sizeof('+symbol+'),'+str(int(half))+','+str(int(flush))+','+str(int(rtz))+'}')
headers.append('static const struct { const char *name; const uint32_t *code; size_t bytes; unsigned half,flush,rtz; } reval_float_modes[]={'+','.join(descriptions)+'};')
(a.out/'float_controls_spv.h').write_text('\n'.join(headers)+'\n')
(a.out/'manifest.json').write_text(json.dumps(dict(variants=records,validation_target='vulkan1.1',console_execution=False,CI=False),indent=2)+'\n')
print(json.dumps(dict(validated_float_control_variants=len(records),console_execution=False,CI=False)))
