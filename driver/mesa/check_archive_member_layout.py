#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise ordered occurrence checks on tiny actual LLVM ELF archives."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from archive_layout import require_same_member_layout
from build_checks import require,BuildInputError,atomic_directory_output
from build_idle_marker import members


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@atomic_directory_output
def check(args):
    args.out.mkdir(parents=True)
    objects=[]
    commands=[]
    def run(command):
        command=[str(value) for value in command]
        result=subprocess.run(command,capture_output=True,timeout=30)
        commands.append(dict(command=command,exit=result.returncode))
        require(result.returncode==0,result.stderr.decode(errors='replace'))
    for index,(directory,name) in enumerate([('one','first.o'),('two','duplicate.o'),
                                            ('three','middle.o'),('four','duplicate.o')]):
        path=args.out/directory
        path.mkdir()
        source=path/'fixture.c'
        source.write_text('/* SPDX-License-Identifier: MIT */\nint fixture_'+str(index)+'='+str(index+1)+';\n')
        output=path/name
        run([args.clang,'--no-default-config','--target=x86_64-unknown-linux-gnu',
             '-std=c11','-ffreestanding','-fno-ident','-c',source,'-o',output])
        require(output.read_bytes().startswith(b'\x7fELF'),'Actual compiler did not emit an ELF fixture')
        objects.append(output)
    archives={}
    for label,indices in [('baseline',[0,1,2,3]),('distinct-reordered',[1,0,2,3]),
                          ('duplicate-moved',[0,2,1,3]),('duplicate-bodies-swapped',[0,3,2,1]),
                          ('missing',[0,1,2])]:
        archive=args.out/(label+'.a')
        run([args.llvm_ar,'qcS',archive,*[objects[i] for i in indices]])
        archives[label]=archive
    before=members(archives['baseline'])
    require(list(before)==[('first.o',0),('duplicate.o',0),('middle.o',0),('duplicate.o',1)],
            'LLVM occurrence fixture did not preserve the requested duplicate names')
    identical=args.out/'identical.a'
    shutil.copyfile(archives['baseline'],identical)
    require_same_member_layout(before,members(identical))
    rejects=[]
    for label in ['distinct-reordered','duplicate-moved','missing']:
        after=members(archives[label])
        if label!='missing': require(before.keys()==after.keys(),'Negative control changed the key set')
        try: require_same_member_layout(before,after)
        except BuildInputError: rejects.append(label)
        else: require(False,'Archive layout negative control was admitted')
    swapped=members(archives['duplicate-bodies-swapped'])
    require_same_member_layout(before,swapped)
    changed=[key for key in before if before[key]!=swapped[key]]
    require(changed==[('duplicate.o',0),('duplicate.o',1)],
            'Per-occurrence content guard did not identify the duplicate body swap')
    report=dict(schema='ps5-LLVM-ordered-member-fixture-v1',actual_compiled_ELF_objects=len(objects),
        actual_LLVM_archives=len(archives),identical_layout_accepted=True,layout_rejections=rejects,
        duplicate_body_swap_detected_by_separate_per_occurrence_hashes=changed,
        baseline_layout=list(before),archive_sha256={name:sha(path) for name,path in archives.items()},
        guard_sha256=sha(Path(__file__).with_name('archive_layout.py')),
        compiler_sha256=sha(args.clang),archiver_sha256=sha(args.llvm_ar),
        commands=commands,object_execution=False,driver_compilation=False,PS5=False,CI=False)
    (args.out/'result.private.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({key:report[key] for key in ['actual_compiled_ELF_objects','actual_LLVM_archives',
        'identical_layout_accepted','layout_rejections','duplicate_body_swap_detected_by_separate_per_occurrence_hashes',
        'guard_sha256','object_execution','driver_compilation','PS5','CI']}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['clang','llvm-ar','out']: parser.add_argument('--'+name,type=Path,required=True)
    check(parser.parse_args())
