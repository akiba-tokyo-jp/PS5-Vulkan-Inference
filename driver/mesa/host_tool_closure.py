# SPDX-License-Identifier: MIT
"""Bind local PE diagnostic tools without changing compiler identities."""
from dataclasses import dataclass
import os
from pathlib import Path
import subprocess

from build_checks import require
from toolchain_closure import SYSTEM_DLLS, pe_imports


@dataclass(frozen=True)
class HostTool:
    executable: Path
    cwd: Path
    search_directories: tuple
    proof: dict


def capture_tool(executable, controls, cwd=None, search_directories=()):
    """Capture declared imports and each bounded DLL namespace, even if empty.

    Windows system DLLs and arbitrary dynamically loaded plugins are outside
    this local static-import proof. No tool or DLL is executed while capturing.
    """
    executable=Path(executable).resolve()
    cwd=Path(cwd).resolve() if cwd is not None else executable.parent
    directories=tuple(dict.fromkeys((executable.parent,cwd,
                                    *(Path(path).resolve() for path in search_directories))))
    namespaces={}
    lookup={}
    for directory in directories:
        require(directory.is_dir(),'The controlled host DLL directory is unavailable')
        paths=controls.inventory(directory,'*.dll','host-tool-DLL-namespace')
        names={}
        for path in sorted(paths):
            require(path.parent==directory,'A host DLL escapes its declared directory')
            name=path.name.lower()
            require(name not in names,'Ambiguous host DLL basename')
            names[name]=path
        lookup[directory]=names
        namespaces[str(directory)]={name:controls.sha256(path) for name,path in names.items()}
    pending=[executable]
    images={}
    system=set()
    while pending:
        image=pending.pop()
        if image in images:
            continue
        data=controls.read(image,'host-tool-PE-image')
        imports=pe_imports(data)
        require(imports is not None,'The local host tool/DLL is not a PE image')
        images[image]=controls.sha256(image)
        for name in sorted(imports):
            local=next((lookup[directory][name] for directory in directories
                        if name in lookup[directory]),None)
            if local is not None:
                pending.append(local)
            else:
                require(name in SYSTEM_DLLS or name.startswith(('api-ms-win-','ext-ms-win-')),
                        'A non-system host DLL import is outside the bounded search directories: '+name)
                system.add(name)
    controls.verify()
    proof=dict(schema='bounded-local-PE-host-tool-v1',executable=str(executable),cwd=str(cwd),
        DLL_search_directories=[str(path) for path in directories],
        DLL_namespaces_sha256=namespaces,PE_images_sha256={str(path):value for path,value in sorted(images.items())},
        system_DLL_imports_unhashed=sorted(system),arbitrary_runtime_loaded_plugins_qualified=False,
        Windows_system_search_qualified=False)
    return HostTool(executable,cwd,directories,proof)


def checked_tool(tool, arguments, controls, input_files=(), **options):
    """Use only captured canonical paths, a fixed cwd and bounded PATH."""
    require(not {'cwd','env','executable','shell'}&options.keys(),
            'Host tool execution cannot override its captured search context')
    inputs=[]
    for path in input_files:
        path=Path(path).resolve()
        controls.add(path,'host-tool-inspected-input')
        inputs.append(path)
    command=[str(tool.executable),*[str(value) for value in arguments],*[str(path) for path in inputs]]
    environment=os.environ.copy()
    environment['PATH']=os.pathsep.join(str(path) for path in tool.search_directories)
    controls.verify()
    result=subprocess.run(command,cwd=tool.cwd,env=environment,capture_output=True,**options)
    controls.verify()
    require(result.returncode==0,'The local host inspection tool failed')
    return result


def inspect_symbols(nm, archive, controls):
    tool=capture_tool(nm,controls)
    result=checked_tool(tool,['--defined-only','--extern-only'],controls,input_files=[archive],text=True)
    return result,tool.proof
