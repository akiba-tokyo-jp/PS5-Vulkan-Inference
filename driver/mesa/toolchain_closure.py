# SPDX-License-Identifier: MIT
"""Inspect a local PE Clang package without executing its compiler or DLLs."""
from pathlib import Path
import re
import struct
from build_checks import require,BuildInputError

SYSTEM_DLLS={'kernel32.dll','ntdll.dll','user32.dll','advapi32.dll','bcrypt.dll','crypt32.dll',
    'ole32.dll','oleaut32.dll','shell32.dll','ws2_32.dll','version.dll','dbghelp.dll','psapi.dll',
    'rpcrt4.dll','ucrtbase.dll','msvcrt.dll','shlwapi.dll','secur32.dll','winmm.dll','imagehlp.dll'}


def pe_imports(data):
    if not data.startswith(b'MZ'):
        return None
    require(len(data)>=64,'Truncated PE DOS header')
    pe=struct.unpack_from('<I',data,60)[0]
    require(pe+24<=len(data) and data[pe:pe+4]==b'PE\0\0','Invalid PE image header')
    sections=struct.unpack_from('<H',data,pe+6)[0]
    optional_size=struct.unpack_from('<H',data,pe+20)[0]
    optional=pe+24
    require(optional+optional_size<=len(data),'Truncated PE optional header')
    magic=struct.unpack_from('<H',data,optional)[0]
    require(magic in (0x10b,0x20b),'Unsupported PE optional header')
    directory=optional+(112 if magic==0x20b else 96)
    count_at=optional+(108 if magic==0x20b else 92)
    require(count_at+4<=optional+optional_size,'Truncated PE data-directory count')
    count=struct.unpack_from('<I',data,count_at)[0]
    require(count<=16 and directory+count*8<=optional+optional_size,'Unsupported PE data directories')
    table=optional+optional_size
    require(table+sections*40<=len(data),'Truncated PE section table')
    mappings=[]
    for index in range(sections):
        at=table+index*40
        virtual_size,virtual_address,raw_size,raw_at=struct.unpack_from('<IIII',data,at+8)
        require(raw_at+raw_size<=len(data),'Truncated PE section contents')
        mappings.append((virtual_address,virtual_address+max(virtual_size,raw_size),raw_at,raw_size))
    def offset(rva,size):
        for first,last,raw,raw_size in mappings:
            if first<=rva<last and rva-first+size<=raw_size:
                return raw+rva-first
        raise BuildInputError('PE import RVA is outside stored section data')
    result=set()
    for number,record_size,name_at in [(1,20,12),(13,32,4)]:
        if number>=count:
            continue
        rva,size=struct.unpack_from('<II',data,directory+number*8)
        if not rva:
            continue
        require(size>=record_size,'Truncated PE import directory')
        terminated=False
        for index in range(size//record_size):
            at=offset(rva+index*record_size,record_size)
            record=data[at:at+record_size]
            if not any(record):
                terminated=True
                break
            if number==13:
                require(struct.unpack_from('<I',record)[0]==1,'Unsupported VA-based delayed import')
            name_rva=struct.unpack_from('<I',record,name_at)[0]
            start=offset(name_rva,1)
            end=data.find(b'\0',start,min(len(data),start+261))
            require(end>start,'Invalid PE import name')
            name=data[start:end].decode('ascii').lower()
            require(re.fullmatch(r'[a-z0-9_.+\-]+\.dll',name),'Invalid PE import basename')
            result.add(name)
        require(terminated,'Unterminated PE import directory')
    return result


def capture_package(driver,snapshot):
    driver=Path(driver).resolve()
    directory=driver.parent
    prefix=directory.parent
    files={}
    system=set()
    def add(path,role):
        path=Path(path).resolve()
        require(path.is_relative_to(prefix),'Toolchain input escapes the selected package')
        if path not in snapshot.files:
            snapshot.add(path,role)
        files[path.relative_to(prefix).as_posix()]=snapshot.sha256(path)
    pending=[driver]
    wrapper=directory/'clang-target-wrapper.exe'
    wrapped=wrapper.is_file() and snapshot.sha256(driver)==snapshot_file_digest(wrapper,snapshot)
    if wrapped:
        add(wrapper,'toolchain-wrapper')
        script=directory/'clang-target-wrapper.sh'
        require(script.is_file(),'Clang wrapper source reference is unavailable')
        add(script,'toolchain-wrapper')
        text=wrapper.read_bytes().decode('utf-16-le',errors='ignore')
        implementations=set(re.findall(r'clang-[0-9]+(?:\.exe)?',text))
        require(len(implementations)==1,'Clang wrapper dispatch is ambiguous')
        name=implementations.pop()
        implementation=directory/(name if name.endswith('.exe') else name+'.exe')
        require(implementation.is_file(),'Clang wrapper implementation is missing')
        add(implementation,'toolchain-implementation')
        pending.append(implementation)
    visited=set()
    while pending:
        image=pending.pop()
        if image in visited:
            continue
        visited.add(image)
        imports=pe_imports(image.read_bytes())
        if imports is None:
            continue
        for name in imports:
            local=directory/name
            if local.is_file():
                add(local,'toolchain-local-dll')
                pending.append(local.resolve())
            else:
                require(name in SYSTEM_DLLS or name.startswith(('api-ms-win-','ext-ms-win-')),
                        'Unresolved non-system toolchain DLL: '+name)
                system.add(name)
    config_paths=snapshot.inventory(directory,'*.cfg','toolchain-config')
    for path in config_paths:
        add(path,'toolchain-config')
    resources=prefix/'lib/clang'
    require(not wrapped or resources.is_dir(),'Clang wrapper resource directory is missing')
    if resources.is_dir():
        # Inventory the version roots together, so adding a new version cannot
        # change default resource selection without failing the next check.
        resource_paths=snapshot.inventory(resources,'*/include/**/*','toolchain-resource')
        require(not wrapped or resource_paths,'Clang wrapper resource headers are missing')
        for path in resource_paths:
            add(path,'toolchain-resource')
    # Invocation aliases remain in canonical commands; they must not change
    # the shared implementation identity merely because both C/C++ are used.
    files.pop(driver.relative_to(prefix).as_posix(),None)
    return dict(schema='local-clang-toolchain-closure-v1',files_sha256=files,
                system_DLL_imports_unhashed=sorted(system),
                package_PE_metadata_inspected=pe_imports(driver.read_bytes()) is not None,
                arbitrary_runtime_loaded_plugins_qualified=False)


def snapshot_file_digest(path,snapshot):
    if path.resolve() not in snapshot.files:
        snapshot.add(path,'toolchain-wrapper')
    return snapshot.sha256(path)
