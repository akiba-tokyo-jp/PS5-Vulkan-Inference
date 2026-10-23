# SPDX-License-Identifier: MIT
"""Dependency closure for manual source overlays; never invoke a build graph."""
from pathlib import Path, PurePosixPath
from functools import lru_cache
import hashlib
import os
import re

from build_checks import require


def patch_commands(directory, patch):
    """Use process-local long-path support for both patch admission and apply."""
    prefix=['git','-c','core.longpaths=true','apply']
    options=['--directory',str(directory),str(patch)]
    return prefix+['--check']+options,prefix+options


def full_dependency_command(command, depfile):
    """Always collect system headers in one compiler-produced Make rule."""
    result=[]
    index=0
    while index<len(command):
        token=command[index]
        require(token not in ('-M','-MM','-MG','-dependency-file','-dependency-target'),
                'Dependency-only or frontend dependency overrides are unsupported')
        require(not (token.startswith('-Wp,') and any(
                part in ('-M','-MM','-MD','-MMD','-MF','-MG','-MP') or part.startswith('-MF')
                for part in token.split(',')[1:])),
                'Forwarded dependency flags require a reviewed expansion plan')
        if token in ('-MD','-MMD','-MP'):
            index+=1
            continue
        if token=='-MF':
            require(index+1<len(command),'Dependency output option has no path')
            index+=2
            continue
        if token.startswith('-MF'):
            index+=1
            continue
        result.append(token)
        index+=1
    return result+['-MD','-MF',str(depfile)]


def changed_paths(text):
    paths=set()
    for old,new in re.findall(r'^--- (\S+)\n\+\+\+ (\S+)\n',text,re.M):
        require(new.startswith('b/'),'Deleted sources are not supported')
        path=new[2:]
        parts=PurePosixPath(path)
        require(not parts.is_absolute() and '..' not in parts.parts and '\\' not in path,
                'Patch path escapes the source overlay')
        require(path.startswith('src/amd/') and parts.suffix in ('.c','.cpp','.h'),
                'Patch must modify an AMD source or header')
        require(old in ('a/'+path,'/dev/null'),'Renames require a reviewed build plan')
        paths.add(path)
    require(paths,'Patch has no supported source changes')
    return paths


@lru_cache(maxsize=None)
def absolute(path,directory):
    path=Path(path)
    # Normalize parent components in the compiler's lexical working directory
    # before resolving a Windows junction or other filesystem alias.
    joined=path if path.is_absolute() else Path(directory)/path
    return (Path(os.path.abspath(joined)) if os.name=='nt' else joined).resolve()


def dependency_build_directory(entries,compile_database):
    """Use the captured compiler working directory, not a relocated DB alias.

    Ninja's report is relative to its original build directory. Canonicalizing
    a database through a junction can move that apparent directory to another
    drive while source paths containing '..' still refer to the logical tree.
    Admit one unambiguous absolute declared directory with the same physical
    build identity. Never guess a replacement for a missing dependency.
    """
    require(type(entries)==list and entries,'Compile database is empty')
    directories=set()
    for entry in entries:
        require(type(entry)==dict and type(entry.get('directory'))==str and
                Path(entry['directory']).is_absolute(),
                'Compile entries require absolute working directories')
        directories.add(Path(os.path.abspath(entry['directory'])))
    require(len(directories)==1,'Dependency report needs one unambiguous declared build directory')
    directory=directories.pop()
    require(directory.is_dir() and directory.resolve()==Path(compile_database).parent.resolve(),
            'Declared build directory differs from the compile database location')
    return directory


def dependency_report(text,build_directory):
    """Parse captured `ninja -t deps` output without starting Ninja or CI."""
    result,current,expected={},None,0
    for line in text.splitlines():
        if not line.strip():
            continue
        if not line.startswith(' '):
            match=re.fullmatch(r'(.*): #deps (\d+), .* \((VALID|STALE)\)',line)
            require(match,'Malformed dependency report header')
            if current is not None:
                require(len(result[current])==expected,'Truncated dependency record')
            current=absolute(match[1],build_directory)
            expected=int(match[2])
            require(match[3]=='VALID','Stale dependencies cannot qualify a header rebuild')
            require(current not in result,'Duplicate dependency record')
            result[current]=set()
        else:
            require(current is not None,'Dependency has no output record')
            result[current].add(absolute(line.strip(),build_directory))
    if current is not None:
        require(len(result[current])==expected,'Truncated dependency record')
    return result


def make_dependencies(text,directory):
    """Read one Clang Make dependency rule, including escaped Windows paths."""
    text=re.sub(r'\\\r?\n',' ',text)
    delimiter=None
    escaped=False
    for index,char in enumerate(text):
        if escaped:
            escaped=False
        elif char=='\\':
            escaped=True
        elif char==':' and (index+1==len(text) or text[index+1].isspace()):
            delimiter=index
            break
    require(delimiter is not None,'Compiler dependency file has no target rule')
    words,word=[],[]
    value=text[delimiter+1:]
    index=0
    while index<len(value):
        char=value[index]
        if char=='\\' and index+1<len(value) and value[index+1] in ' \\#:$\t':
            word.append(value[index+1])
            index+=2
            continue
        if char=='$' and index+1<len(value) and value[index+1]=='$':
            word.append('$')
            index+=2
            continue
        require(char!='#','Unescaped comment in compiler dependency file')
        require(not (char==':' and (index+1==len(value) or value[index+1].isspace())),
                'Multiple compiler dependency rules require a reviewed parser')
        if char.isspace():
            if word:
                words.append(''.join(word))
                word=[]
        else:
            word.append(char)
        index+=1
    if word:
        words.append(''.join(word))
    require(words,'Compiler dependency rule is empty')
    result={absolute(path,directory) for path in words}
    require(all(path.is_file() for path in result),'Compiler dependency is unavailable')
    return result


def validate_compile_command(command):
    require(command and all(isinstance(token,str) for token in command),'Invalid compiler argument list')
    for token in command:
        require(not token.startswith('@'),'Compiler response files require a reviewed expansion plan')
        require(not token.startswith(('-include','-imacros')),
                'Forced compiler includes are not supported by the source overlay')
        require(token!='--config' and not token.startswith('--config='),
                'Compiler configuration files require a reviewed expansion plan')


def source_entries(entries,archive_members,argv):
    mapped={}
    for entry in entries:
        command=list(entry['arguments']) if 'arguments' in entry else argv(entry['command'])
        validate_compile_command(command)
        require('-o' in command and '-c' in command,'Compile entry lacks output or source')
        output=absolute(command[command.index('-o')+1],entry['directory'])
        matching=[key for key in archive_members if key[0]==output.name]
        if not matching:
            continue
        if len(matching)>1:
            require(output.is_file(),'Duplicate member requires an existing reference object')
            digest=hashlib.sha256(output.read_bytes()).hexdigest()
            matching=[key for key in matching if archive_members[key]==digest]
            require(len(matching)==1,'Duplicate archive occurrence is ambiguous')
        key=matching[0]
        selected=dict(entry=entry,command=command,output=output,
                      source=absolute(entry['file'],entry['directory']))
        if key in mapped:
            previous=mapped[key]
            if previous['source']==selected['source'] and previous['command']==selected['command']:
                continue
            old_exists,new_exists=previous['output'].is_file(),output.is_file()
            require(old_exists!=new_exists,'Ambiguous compile entries for '+output.name)
            if old_exists:
                continue
        mapped[key]=selected
    return mapped


def select_closure(mapped,changes,source_root,dependencies,rebuild_all=False):
    root=Path(source_root).resolve()
    changed={(root/p).resolve() for p in changes}
    if any(p.suffix=='.h' for p in changed):
        require(dependencies is not None,'Header changes require a complete dependency report')
        require(all(item['output'] in dependencies for item in mapped.values()),
                'Dependency report does not cover every mapped translation unit')
    selected={}
    for key,item in mapped.items():
        deps=set() if dependencies is None else dependencies.get(item['output'],set())
        if rebuild_all or item['source'] in changed or deps & changed:
            selected[key]=dict(item,dependencies=deps)
    touched={p for p in changed if p.suffix in ('.c','.cpp')}
    require(touched<={i['source'] for i in selected.values()},'Changed implementation is not in this archive')
    require(selected,'No archive member depends on these changes')
    return selected


def overlay_command(command,directory,source_root,overlay):
    validate_compile_command(command)
    root,overlay=Path(source_root).resolve(),Path(overlay).resolve()
    result=[]
    index=0
    while index<len(command):
        token=command[index]
        separate=token in ('-I','-iquote','-isystem')
        joined=token.startswith('-I') and len(token)>2
        if separate or joined:
            value=command[index+1] if separate else token[2:]
            include=absolute(value,directory)
            if include.is_relative_to(root):
                result += [token if separate else '-I',str(overlay/include.relative_to(root))]
            result += [token,value] if separate else [token]
            index+=2 if separate else 1
        else:
            result.append(token)
            index+=1
    return result
