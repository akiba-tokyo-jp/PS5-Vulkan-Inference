#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise real local Git patch application, conflict and explicit update."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
from build_checks import require,atomic_directory_output,BuildInputError
from build_idle_marker import PIN
from patch_plan import validate


@atomic_directory_output
def check(args):
    args.out.mkdir(parents=True)
    repo=args.out/'local-source'
    repo.mkdir()
    log=[]
    def git(*arguments,expected=0):
        result=subprocess.run(['git','-c','core.hooksPath='+str(args.out/'empty-hooks'),
                               '-c','core.autocrlf=false',
                               '-c','user.name=Offline fixture','-c','user.email=fixture@example.invalid',
                               *arguments],cwd=repo,capture_output=True)
        log.append(dict(arguments=list(arguments),exit=result.returncode,
                        stderr=result.stderr.decode(errors='replace')))
        require(result.returncode==expected,'Unexpected local Git fixture result: '+result.stderr.decode(errors='replace'))
        return result.stdout.decode()
    git('init','-q')
    path=repo/'src/amd/test/unit.c'
    path.parent.mkdir(parents=True)
    original='/* SPDX-License-Identifier: MIT */\n\nint fixture(void)\n{\n   return 1;\n}\n'
    path.write_text(original,newline='\n')
    git('add','src/amd/test/unit.c')
    git('commit','-qm','Create the immutable local fixture control')
    base=git('rev-parse','HEAD').strip()
    path.write_text(original.replace('return 1','return 2'),newline='\n')
    patch=git('diff','--binary','--full-index')
    patch_file=args.out/'change.patch'
    patch_file.write_text(patch,newline='\n')
    path.write_text(original,newline='\n')
    git('apply','--check',str(patch_file))
    git('apply',str(patch_file))
    def CPU_oracle(tag):
        main=args.out/(tag+'-main.c')
        main.write_text('/* SPDX-License-Identifier: MIT */\nint fixture(void);int main(void){return fixture()==2?0:1;}\n')
        executable=args.out/(tag+'.exe')
        result=subprocess.run([str(args.clang),'-std=c11','-O2','-Wall','-Wextra','-Werror',str(path),str(main),'-o',str(executable)],capture_output=True)
        require(result.returncode==0,result.stderr.decode(errors='replace'))
        require(subprocess.run([str(executable)],capture_output=True).returncode==0,'Patched CPU semantic oracle failed')
    CPU_oracle('control-apply')
    path.write_text(original,newline='\n')
    path.write_text('/* Independent upstream annotation. */\n'+original,newline='\n')
    git('add','src/amd/test/unit.c')
    git('commit','-qm','Advance the public-style fixture source independently')
    git('apply','--3way','--index',str(patch_file))
    CPU_oracle('three-way')
    git('commit','-qm','Preserve the successful explicit fixture forward port')
    git('switch','-qc','conflict-control',base)
    path.write_text(original.replace('return 1','return 3'),newline='\n')
    git('add','src/amd/test/unit.c')
    git('commit','-qm','Create an intentional semantic conflict')
    git('apply','--3way','--index',str(patch_file),expected=1)
    require(bool(git('ls-files','-u').strip()),'Semantic conflict was silently accepted')
    git('restore','--source=HEAD','--staged','--worktree','src/amd/test/unit.c')
    path.write_text(path.read_text().replace('return 3','return 2'),newline='\n')
    updated=git('diff','--binary','--full-index')
    update_file=args.out/'explicit-update.patch'
    update_file.write_text(updated,newline='\n')
    git('restore','--source=HEAD','--worktree','src/amd/test/unit.c')
    git('apply','--check',str(update_file))
    git('apply',str(update_file))
    CPU_oracle('explicit-update')
    registry=dict(schema='ps5-patch-lifecycle-v1',mesa_pin=PIN,patches={
        'change.patch':dict(requires=[],conflicts=[],offline_status='passed',native_status='prohibited-pending',
                            sha256=hashlib.sha256(patch_file.read_bytes()).hexdigest()),
        'explicit-update.patch':dict(requires=['change.patch'],conflicts=[],offline_status='passed',native_status='prohibited-pending',
                                     sha256=hashlib.sha256(update_file.read_bytes()).hexdigest())})
    validate(registry,args.out,['change.patch','explicit-update.patch'])
    rejects=0
    for broken,names in [(registry,['explicit-update.patch']),
                         (dict(registry,mesa_pin='unknown'),['change.patch'])]:
        try: validate(broken,args.out,names)
        except BuildInputError: rejects+=1
        else: require(False,'Invalid lifecycle plan was accepted')
    cyclic=copy.deepcopy(registry)
    cyclic['patches']['change.patch']['requires']=['explicit-update.patch']
    try: validate(cyclic,args.out,['change.patch','explicit-update.patch'])
    except BuildInputError: rejects+=1
    else: require(False,'Dependency cycle was accepted')
    patch_file.write_text(patch+'\n')
    try: validate(registry,args.out,['change.patch'])
    except BuildInputError: rejects+=1
    else: require(False,'Changed patch bytes were accepted')
    result=dict(schema='ps5-pc-patch-lifecycle-v1',actual_git_cases=4,actual_CPU_oracles=3,
                dependency_pin_cycle_digest_rejections=rejects,source_control_commit=base,
                GPU_execution=False,console_execution=False,CI=False)
    (args.out/'git.private.json').write_text(json.dumps(log,indent=2)+'\n')
    (args.out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['clang','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    check(parser.parse_args())
