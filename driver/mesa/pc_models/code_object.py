# SPDX-License-Identifier: MIT
"""Bounded public ELF64/AMDGPU structural inspection, never a code loader."""
import struct
from pc_models.queue_contract import AdmissionError


MAX_IMAGE=16*1024*1024
RUNTIME_REQUIREMENTS=('agent_discovery','queue_abi','GPU_virtual_memory','completion_signals',
    'fault_ownership','code_object_loader','device_library_abi','target_ISA_qualification',
    'legal_public_sources')


def need(value,message):
    if not value: raise AdmissionError(message)


def inspect(data):
    need(isinstance(data,bytes) and 64<=len(data)<=MAX_IMAGE,'Invalid bounded code object size')
    need(data[:7]==b'\x7fELF\x02\x01\x01','Only ELF64 little-endian version 1 is inspected')
    kind,machine,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,shsize,shnum,shstr=struct.unpack_from('<HHIQQQIHHHHHH',data,16)
    need(kind in (1,3) and machine==224 and version==1 and ehsize==64,'Not a supported structural AMDGPU ELF input')
    need(phnum<=128 and shnum<=4096 and shstr!=65535,'Extended or excessive ELF tables are not inspected')
    def span(offset,size):
        need(0<=offset<=len(data) and 0<=size<=len(data)-offset,'ELF range is outside the image')
    need(not phnum or phsize==56,'Unexpected ELF64 program header size')
    need(not shnum or shsize==64,'Unexpected ELF64 section header size')
    need(shnum or (shoff==0 and shstr==0),'Extended section counts are unsupported')
    need(not shnum or shstr<shnum,'Invalid section-string table index')
    span(phoff,phnum*phsize)
    span(shoff,shnum*shsize)
    loads=[]
    notes=[]
    for index in range(phnum):
        typ,access,offset,address,physical,filesz,memsz,align=struct.unpack_from('<IIQQQQQQ',data,phoff+index*56)
        span(offset,filesz)
        need(address+memsz<1<<64,'ELF virtual address range overflows')
        need(align in (0,1) or align&(align-1)==0,'ELF alignment is not a power of two')
        if typ==1:
            need(filesz<=memsz and (not align or address%align==offset%align),'Invalid load segment extent/alignment')
            need(not (access&1 and access&2),'Writable executable load segment rejected')
            need(not any(address<other[1] and other[0]<address+memsz for other in loads),'Overlapping load segments rejected')
            loads.append((address,address+memsz))
        if typ==4:
            cursor,end=offset,offset+filesz
            while cursor<end:
                need(len(notes)<4096,'Excessive ELF note count')
                need(end-cursor>=12,'Truncated ELF note')
                namesz,descsz,note_type=struct.unpack_from('<III',data,cursor)
                cursor+=12
                name_end=cursor+namesz
                desc_at=cursor+((namesz+3)&~3)
                next_at=desc_at+((descsz+3)&~3)
                need(name_end<=end and next_at<=end,'ELF note payload exceeds its segment')
                need(namesz<=256 and (not namesz or data[name_end-1]==0),'Invalid ELF note name')
                notes.append(dict(type=note_type,name_hex=data[cursor:name_end].hex(),descriptor_bytes=descsz))
                cursor=next_at
    for index in range(shnum):
        _,typ,_,_,offset,size,_,_,align,_=struct.unpack_from('<IIQQQQIIQQ',data,shoff+index*64)
        need(align in (0,1) or align&(align-1)==0,'Invalid section alignment')
        if typ!=8: span(offset,size)  # SHT_NOBITS occupies no stored file bytes.
    return dict(structural_ELF64_AMDGPU=True,OSABI=data[7],ABI_version=data[8],raw_flags=flags,
        entry_address=entry,load_segments=len(loads),notes=notes,
        ISA_compatibility_verified=False,runtime_ABI_verified=False,native_load_allowed=False)


def runtime_admission(requirements,object_report):
    missing=[name for name in RUNTIME_REQUIREMENTS if requirements.get(name) is not True]
    if missing or not object_report.get('ISA_compatibility_verified') or not object_report.get('runtime_ABI_verified'):
        raise AdmissionError('Code-object structure does not establish runtime/ISA/ownership compatibility')
    # This offline tool has no native loader, even for an externally qualified report.
    return dict(requirements_complete=True,native_runtime_implemented=False,native_load_allowed=False)
