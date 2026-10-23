#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Link the real corpus runner with public Vulkan CPU service stubs only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
from build_checks import require,atomic_directory_output


def stub_source(source,header):
    names=set(re.findall(r'\b(vk\w+)\(',source))
    prototypes={name:(ret,args) for ret,name,args in re.findall(
        r'VKAPI_ATTR\s+(\w+)\s+VKAPI_CALL\s+(vk\w+)\s*\((.*?)\);',header,re.S) if name in names}
    require(set(prototypes)==names,'Public Vulkan declarations do not cover the runner')
    bodies={
        'vkCreateInstance':'*pInstance=(VkInstance)(uintptr_t)1;',
        'vkEnumeratePhysicalDevices':'''if(!strcmp(mode(),"no-device")){*pPhysicalDeviceCount=0;return VK_SUCCESS;}
            if(!pPhysicalDevices){*pPhysicalDeviceCount=2;}else{pPhysicalDevices[0]=(VkPhysicalDevice)(uintptr_t)2;pPhysicalDevices[1]=(VkPhysicalDevice)(uintptr_t)3;*pPhysicalDeviceCount=2;}''',
        'vkGetPhysicalDeviceQueueFamilyProperties':'''if(!pQueueFamilyProperties){*pQueueFamilyPropertyCount=1;return;}
            memset(pQueueFamilyProperties,0,sizeof(*pQueueFamilyProperties));pQueueFamilyProperties[0].queueFlags=VK_QUEUE_COMPUTE_BIT;
            pQueueFamilyProperties[0].queueCount=1;pQueueFamilyProperties[0].timestampValidBits=64;''',
        'vkGetPhysicalDeviceProperties':'''memset(pProperties,0,sizeof(*pProperties));pProperties->limits.maxComputeWorkGroupCount[0]=65535;
            pProperties->limits.timestampPeriod=!strcmp(mode(),"invalid-period")?NAN:1;''',
        'vkGetPhysicalDeviceMemoryProperties':'''memset(pMemoryProperties,0,sizeof(*pMemoryProperties));pMemoryProperties->memoryTypeCount=1;
            pMemoryProperties->memoryTypes[0].propertyFlags=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;''',
        'vkGetPhysicalDeviceFeatures2':'',
        'vkCreateDevice':'*pDevice=(VkDevice)(uintptr_t)4;',
        'vkGetDeviceQueue':'*pQueue=(VkQueue)(uintptr_t)5;',
        'vkCreateBuffer':'if(++buffers>3)return VK_ERROR_OUT_OF_DEVICE_MEMORY;*pBuffer=(VkBuffer)(uintptr_t)buffers;',
        'vkGetBufferMemoryRequirements':'pMemoryRequirements->size=64;pMemoryRequirements->alignment=16;pMemoryRequirements->memoryTypeBits=1;',
        'vkAllocateMemory':'if(pAllocateInfo->allocationSize>64)return VK_ERROR_OUT_OF_DEVICE_MEMORY;*pMemory=(VkDeviceMemory)(uintptr_t)buffers;',
        'vkMapMemory':'*ppData=storage[(uintptr_t)memory-1];',
        'vkAllocateCommandBuffers':'*pCommandBuffers=(VkCommandBuffer)(uintptr_t)6;',
        'vkAllocateDescriptorSets':'*pDescriptorSets=(VkDescriptorSet)(uintptr_t)7;',
        'vkGetQueryPoolResults':'((uint64_t*)pData)[0]=1000;((uint64_t*)pData)[1]=!strcmp(mode(),"zero-timestamp")?1000:2000;',
        # Deliberately a CPU byte-copy service, not shader interpretation.
        'vkCmdDispatch':'if(strcmp(mode(),"wrong-output"))memcpy(storage[2],storage[0],4);',
    }
    outputs={'vkCreateFence':('pFence','VkFence'),'vkCreateQueryPool':('pQueryPool','VkQueryPool'),
        'vkCreateCommandPool':('pCommandPool','VkCommandPool'),'vkCreateShaderModule':('pShaderModule','VkShaderModule'),
        'vkCreateComputePipelines':('pPipelines','VkPipeline'),'vkCreatePipelineLayout':('pPipelineLayout','VkPipelineLayout'),
        'vkCreateDescriptorSetLayout':('pSetLayout','VkDescriptorSetLayout'),'vkCreateDescriptorPool':('pDescriptorPool','VkDescriptorPool')}
    for name,(output,typ) in outputs.items(): bodies[name]='*'+output+'=('+typ+')(uintptr_t)8;'
    text='''/* SPDX-License-Identifier: MIT */
/* CPU lifecycle stubs. No Vulkan loader, PS5 adapter or GPU execution. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
static unsigned buffers;
static unsigned char storage[3][64];
static const char *mode(void){const char *v=getenv("CORPUS_CPU_STUB_MODE");return v?v:"";}
'''
    for name,(ret,args) in sorted(prototypes.items()):
        text+='VKAPI_ATTR '+ret+' VKAPI_CALL '+name+'('+args+'){fprintf(stderr,"CPU_STUB:'+name+'\\n");'
        if ret=='VkResult':
            text+='if(!strcmp(mode(),"'+name+'"))return '+('VK_ERROR_INCOMPATIBLE_DRIVER' if name=='vkCreateInstance' else 'VK_ERROR_DEVICE_LOST')+';'
        if name in bodies: text+=bodies[name]
        elif not (name.startswith(('vkDestroy','vkFree','vkUnmap','vkCmd')) or name in ['vkUpdateDescriptorSets','vkBindBufferMemory','vkBeginCommandBuffer','vkEndCommandBuffer','vkQueueSubmit','vkWaitForFences']):
            raise ValueError('No reviewed CPU stub behavior for '+name)
        if ret=='VkResult': text+='return VK_SUCCESS;'
        text+='}\n'
    return text


@atomic_directory_output
def check(args):
    args.out.mkdir(parents=True)
    runner=Path(__file__).with_name('corpus')/'corpus_runner.c'
    stub=args.out/'cpu_vulkan_services.c'
    stub.write_text(stub_source(runner.read_text(),(args.headers/'vulkan/vulkan_core.h').read_text()))
    binary=args.out/'corpus_runner_CPU_stubs.exe'
    command=[str(args.clang),'-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-parameter',
             '-I'+str(args.headers),str(runner),str(stub),'-o',str(binary)]
    compiled=subprocess.run(command,capture_output=True)
    require(compiled.returncode==0,compiled.stderr.decode(errors='replace'))
    shader=args.out/'fixture.spv'
    shader.write_bytes(struct.pack('<5I',0x07230203,0x00010500,0,1,0))
    # The CPU stub ignores shader contents and copies one input word only.
    first=args.out/'input.bin';first.write_bytes(struct.pack('<f',6.5))
    reference=args.out/'reference.bin';reference.write_bytes(first.read_bytes())
    base=['--run-authorized',str(shader),str(first),str(first),str(reference),'1','1','1','1','1','2']
    results=[]
    def run(label,arguments,mode,expected):
        environment=dict(os.environ,CORPUS_CPU_STUB_MODE=mode)
        result=subprocess.run([str(binary),*arguments],env=environment,capture_output=True,timeout=10)
        require(result.returncode==expected,'Unexpected CPU runner result: '+label+' '+result.stderr.decode(errors='replace'))
        trace=re.findall(r'CPU_STUB:(vk\w+)',result.stderr.decode())
        results.append(dict(label=label,mode=mode,exit=result.returncode,trace=trace,stdout=result.stdout.decode(),stderr=result.stderr.decode()))
        return trace,result
    run('missing-arguments',[],'',2)
    bad=base.copy();bad[-1]='0';run('zero-iterations',bad,'',2)
    bad=base.copy();bad[2]=str(args.out/'absent.bin');run('missing-input',bad,'',2)
    unaligned=args.out/'unaligned.spv';unaligned.write_bytes(b'bad')
    bad=base.copy();bad[1]=str(unaligned);run('unaligned-shader',bad,'',2)
    run('loader-unavailable',base,'vkCreateInstance',1)
    for mode in ['no-device','invalid-period','vkCreateDevice','vkCreateBuffer','vkAllocateMemory','vkBindBufferMemory','vkMapMemory','vkCreateShaderModule','vkCreateComputePipelines']:
        trace,_=run('failure-'+mode,base,mode,1)
        require(trace[-1]=='vkDestroyInstance','Known-idle failure did not close the CPU instance')
    for mode in ['vkQueueSubmit','vkWaitForFences']:
        trace,result=run('ambiguous-'+mode,base,mode,1)
        require(not any(name.startswith(('vkDestroy','vkFree','vkUnmap')) for name in trace),'Ambiguous completion released owned resources')
        require(b'Ambiguous completion' in result.stderr,'Ambiguous completion was not explicit')
    for mode in ['vkGetQueryPoolResults','zero-timestamp','wrong-output']:
        trace,_=run('completed-'+mode,base,mode,1)
        require(trace[-1]=='vkDestroyInstance','Proven-idle failure did not close resources')
    trace,result=run('CPU-copy-reference-success',base,'',0)
    require(json.loads(result.stdout)['reference_exact'] and trace.count('vkFreeMemory')==3 and trace.count('vkDestroyBuffer')==3,
            'CPU-copy reference/cleanup path failed')
    report=dict(schema='corpus-runner-CPU-stub-execution-v1',cases=len(results),results=results,
        runner_SHA256=hashlib.sha256(runner.read_bytes()).hexdigest(),stub_SHA256=hashlib.sha256(stub.read_bytes()).hexdigest(),
        Vulkan_loader_linked=False,shader_execution=False,GPU_execution=False,PS5=False,CI=False)
    (args.out/'result.private.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({key:report[key] for key in ['schema','cases','Vulkan_loader_linked','shader_execution','GPU_execution','PS5','CI']}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['clang','headers','out']: parser.add_argument('--'+name,type=Path,required=True)
    check(parser.parse_args())
