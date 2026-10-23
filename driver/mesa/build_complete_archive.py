#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepare one complete offline archive from fresh bounded object-only shards."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import uuid

from archive_layout import require_same_member_layout
from build_checks import atomic_directory_output, require
from build_idle_marker import PIN, ROOT, members, run, windows_argv
from build_members import replace_occurrences
from build_plan import source_entries
from build_provenance import ControlInputSnapshot, capture_compilers, digest, file_digest

MIN_FREE_BYTES = 4 * 1024**3
HERE = Path(__file__).resolve().parent


def key(value):
    require(type(value) in (list, tuple) and len(value) == 2, 'Invalid object member key')
    name, occurrence = value
    require(type(name) == str and name and name not in ('.', '..') and
            '/' not in name and '\\' not in name and ':' not in name,
            'Object member name must be a basename')
    require(type(occurrence) == int and occurrence >= 0, 'Invalid member occurrence')
    return name, occurrence


def partition(keys, count, index):
    require(type(count) == int and 2 <= count <= 4 and type(index) == int and 0 <= index < count,
            'Select two to four complete object shards')
    ordered = sorted(key(k) for k in keys)
    require(len(set(ordered)) == len(ordered), 'Duplicate base member key')
    return ordered[index::count]


def object_path(directory, member):
    name, occurrence = key(member)
    path = directory / name if occurrence == 0 else directory / ('occurrence-' + str(occurrence)) / name
    require(not path.is_symlink() and path.resolve().is_relative_to(directory.resolve()),
            'Compiled object escapes its known completed shard')
    return path


def check_object(path, record):
    require(path.is_file() and not path.is_symlink(), 'Completed compiled object is unavailable')
    require(type(record.get('bytes')) == int and record['bytes'] >= 64 and
            path.stat().st_size == record['bytes'], 'Compiled object byte count changed')
    with path.open('rb') as stream:
        header = stream.read(64)
    require(len(header) == 64 and header[:7] == b'\x7fELF\x02\x01\x01' and
            struct.unpack_from('<HHI', header, 16) == (1, 62, 1) and
            struct.unpack_from('<H', header, 52)[0] == 64,
            'Expected an ELF64 little-endian x86_64 relocatable object')
    require(re.fullmatch(r'[0-9a-f]{64}', str(record.get('sha256', ''))) is not None and
            file_digest(path) == record['sha256'], 'Compiled object content changed')


def relocated(path, prepared, completed):
    path = Path(path)
    require(path.is_absolute(), 'Shard proof paths must be absolute')
    if path.is_relative_to(prepared):
        value = completed / path.relative_to(prepared)
        require(not value.is_symlink() and value.resolve().is_relative_to(completed.resolve()),
                'Relocated shard proof escapes the completed output')
        return value
    return path


def verify_proof_files(manifest, completed):
    prepared = Path(manifest.get('preparation_output_directory', ''))
    require(prepared.is_absolute() and prepared.parent.resolve() == completed.parent.resolve() and
            re.fullmatch(re.escape('.' + completed.name + '.partial-') + r'[0-9a-f]{32}', prepared.name),
            'Shard preparation prefix does not match its known fresh output')
    dependencies = manifest.get('dependency_snapshot_sha256')
    require(type(dependencies) == dict and dependencies, 'Shard dependency proof is incomplete')
    controls = manifest['provenance'].get('control_inputs_sha256')
    require(type(controls) == dict and controls, 'Shard control proof is incomplete')
    checked = {}
    for path, value in dependencies.items():
        actual = relocated(path, prepared, completed)
        require(re.fullmatch(r'[0-9a-f]{64}', str(value)) is not None and
                actual.is_file() and file_digest(actual) == value, 'Shard dependency content changed')
        checked[str(actual)] = value
    for path, value in controls.items():
        require(type(value) == dict and type(value.get('roles')) == list and value['roles'],
                'Shard control input has no role proof')
        actual = relocated(path, prepared, completed)
        expected = value.get('sha256')
        require(re.fullmatch(r'[0-9a-f]{64}', str(expected)) is not None and
                actual.is_file() and file_digest(actual) == expected, 'Shard control content changed')
        require(str(actual) not in checked or checked[str(actual)] == expected,
                'Conflicting shard input proofs')
        checked[str(actual)] = expected
    return checked


def validate_shard(directory, manifest, expected, index, count, total, common):
    require(directory.is_dir() and not directory.is_symlink() and
            not (directory / 'FAILED.private.json').exists(), 'Shard was not completed successfully')
    require(type(manifest) == dict and manifest.get('schema') == 'ps5-selected-mesa-objects-v1' and
            manifest.get('rebuild_all') is True and manifest.get('archive_sha256') is None and
            manifest.get('changed_members') is None and 'archive_sha256' in manifest and
            'changed_members' in manifest, 'Shard is not a complete objects-only preparation')
    require(type(manifest.get('object_shard')) == dict and
            all(type(manifest['object_shard'].get(k)) == int for k in ['count','index','total_member_occurrences']),
            'Shard partition values must be integers')
    require(manifest.get('object_shard') == dict(count=count, index=index, total_member_occurrences=total),
            'Shard partition metadata differs')
    for field in ('mesa_commit', 'base_archive_sha256', 'patches', 'experimental_defines', 'dependency_report_sha256'):
        require(manifest.get(field) == common[field], 'Shard build identity differs: ' + field)
    require(manifest.get('fresh_compiler_dependencies') is True and
            manifest.get('source_checkout_modified') is False and manifest.get('console_execution') is False and
            manifest.get('CI') is False and
            manifest.get('dependency_verification') == 'global-boundaries-and-per-unit-actual-closure' and
            type(manifest.get('dependency_file_hash_checks')) == int and manifest['dependency_file_hash_checks'] > 0,
            'Shard lacks completed dependency/no-execution proof')
    provenance = manifest.get('provenance', {})
    require(type(provenance) == dict, 'Missing shard provenance')
    for field in ('downstream_revision', 'compiler_sha256', 'archiver_sha256', 'compile_database_sha256'):
        require(provenance.get(field) == common[field], 'Shard toolchain/source identity differs: ' + field)
    require(provenance.get('downstream_tracked_dirty') is False and
            provenance.get('downstream_diff_sha256') == hashlib.sha256(b'').hexdigest() and
            provenance.get('complete_dependency_inventory') is True and
            provenance.get('control_inputs_captured_before_use') is True and
            provenance.get('console_execution') is False and provenance.get('CI') is False,
            'Shard source revision or before-use dependency proof is not clean/complete')
    records = manifest.get('compiled_objects')
    require(type(records) == list and all(type(r) == dict for r in records), 'Missing compiled object inventory')
    actual = [key(r.get('member')) for r in records]
    require(actual == expected and len(set(actual)) == len(actual) and
            [key(k) for k in manifest.get('rebuilt_members', [])] == expected,
            'Shard is not the exact expected sorted strided partition')
    passes = manifest.get('dependency_closure_passes', {})
    require(type(passes) == dict and set(passes) == {name + '#' + str(occurrence) for name, occurrence in expected} and
            all(type(n) == int and 1 <= n <= 4 for n in passes.values()),
            'Shard compiler dependency closure is incomplete')
    objects = {}
    for member, record in zip(actual, records):
        path = object_path(directory, member)
        check_object(path, record)
        objects[member] = path
    proofs = verify_proof_files(manifest, directory)
    return objects, proofs


def exact_union(expected, pieces):
    result = {}
    for piece in pieces:
        require(not set(result) & set(piece), 'Object shards overlap')
        result.update(piece)
    require(set(result) == set(expected), 'Object shards do not cover every base member occurrence')
    return result


def validate_archive(before, after, objects):
    require_same_member_layout(before, after)
    require(set(objects) == set(before), 'Full archive replacement inventory is incomplete')
    require(all(after[k] == file_digest(objects[k]) for k in before),
            'Final archive member differs from its completed compiled object')


def verified_archive(path, before, objects):
    verified = file_digest(path)
    after = members(path)
    require(file_digest(path) == verified, 'Archive changed while validating member contents')
    validate_archive(before, after, objects)
    return after, verified


def verify_source_inventory(directory, expected):
    actual = {}
    for path in directory.rglob('*'):
        require(not path.is_symlink(), 'Consolidated source contains a symbolic link')
        if path.is_file():
            actual[path.relative_to(directory).as_posix()] = file_digest(path)
    require(actual == expected, 'Consolidated source inventory or contents changed')


def verify_output_files(archive, verified_digest, source, inventory):
    require(file_digest(archive) == verified_digest, 'Verified archive changed before publication')
    verify_source_inventory(source, inventory)


def source_revision():
    require(not run(['git', 'status', '--porcelain'], ROOT).strip(),
            'Complete preparation requires a clean downstream source checkout')
    return run(['git', 'rev-parse', 'HEAD'], ROOT).decode().strip()


def enough_space(directory, minimum=MIN_FREE_BYTES):
    free = shutil.disk_usage(directory).free
    require(free >= minimum,
            'At least ' + str(minimum) + ' free bytes are required before preparation')
    return free


def parallelism(count, workers):
    require(type(count) == int and 2 <= count <= 4 and
            type(workers) == int and 1 <= workers <= count,
            'Use two to four shards and one to shard-count workers')


def fresh_shards(local, count, token):
    require(re.fullmatch(r'[0-9a-f]{12}', token) is not None, 'Invalid private run token')
    paths = [local / ('a' + token + '-s' + str(i)) for i in range(count)]
    require(all(not p.exists() and not p.is_symlink() for p in paths), 'A generated shard path is not fresh')
    return paths


def launch_shards(commands, output, workers):
    parallelism(len(commands), workers)
    def launch(index):
        try:
            process = subprocess.run(commands[index], cwd=ROOT, capture_output=True)
        except OSError as error:
            (output / ('shard-' + str(index) + '.private.log')).write_text(str(error))
            return dict(index=index, returncode=None, launch_error=type(error).__name__)
        (output / ('shard-' + str(index) + '.private.log')).write_bytes(process.stdout + process.stderr)
        return dict(index=index, returncode=process.returncode)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        exits = list(pool.map(launch, range(len(commands))))
    (output / 'shard-exits.private.json').write_text(json.dumps(exits, indent=2)+'\n')
    require(all(item['returncode'] == 0 for item in exits), 'A fresh object shard failed; no archive is published')
    return exits


def collect_sources(shards, output):
    inventory = {}
    for shard in shards:
        for path in sorted((shard / 'source').rglob('*')):
            require(not path.is_symlink(), 'Source overlay must not contain symbolic links')
            if not path.is_file():
                continue
            relative = path.relative_to(shard / 'source')
            value = file_digest(path)
            if relative in inventory:
                require(inventory[relative][1] == value, 'Completed shard source overlays conflict')
            else:
                inventory[relative] = (path, value)
    require(inventory, 'Completed source overlay inventory is empty')
    for relative, (path, value) in inventory.items():
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        require(file_digest(target) == value, 'Consolidated source copy changed')
    return {relative.as_posix(): value for relative, (_, value) in inventory.items()}


@atomic_directory_output
def prepare(args):
    parallelism(args.shard_count, args.workers)
    require(all(re.fullmatch(r'RADV_PS5_EXPERIMENT_[A-Z0-9_]+=1', value) for value in args.define),
            'Invalid experiment define')
    initial_free = enough_space(args.out.parent)
    revision = source_revision()
    controls = ControlInputSnapshot()
    controls.build_tools(HERE)
    for path, role in [(args.archive, 'base-archive'), (args.compile_commands, 'compile-database'),
                       (args.llvm_ar, 'archiver-executable'), (Path(sys.executable), 'preparer-python')]:
        controls.add(path, role)
    patches = [Path(p).resolve() for p in args.patch]
    for patch in patches:
        controls.add(patch, 'source-patch')
    if args.dependency_report:
        controls.add(args.dependency_report, 'dependency-report')
    require(re.fullmatch(r'[0-9a-f]{64}', args.expected_base_sha256) is not None and
            controls.sha256(args.archive) == args.expected_base_sha256, 'Wrong immutable base archive')
    require(run(['git', '-C', args.mesa_source, 'rev-parse', 'HEAD']).decode().strip() == PIN and
            not run(['git', '-C', args.mesa_source, 'status', '--porcelain']).strip(), 'Pinned Mesa must be clean')
    before = members(args.archive)
    require(len(before) == 704, 'Expected every occurrence of the pinned 704-member archive')
    mapped = source_entries(json.loads(controls.read(args.compile_commands, 'compile-database')), before, windows_argv)
    require(set(mapped) == set(before), 'Complete archive source mapping is incomplete')
    compiler_identity = capture_compilers({Path(item['command'][0]) for item in mapped.values()}, controls)
    common = dict(mesa_commit=PIN, base_archive_sha256=args.expected_base_sha256,
        patches=[dict(name=p.name, sha256=controls.sha256(p)) for p in patches], experimental_defines=args.define,
        dependency_report_sha256=controls.sha256(args.dependency_report) if args.dependency_report else None,
        downstream_revision=revision, compiler_sha256=compiler_identity,
        archiver_sha256=controls.sha256(args.llvm_ar), compile_database_sha256=controls.sha256(args.compile_commands))
    out = args.out.resolve()
    out.mkdir()
    token = uuid.uuid4().hex[:12]
    # Siblings keep the compiler's atomic staging paths short on Windows.
    shards = fresh_shards(ROOT / '.local', args.shard_count, token)
    commands = []
    for index, shard in enumerate(shards):
        command = [sys.executable, str(HERE / 'build_members.py'), '--mesa-source', str(args.mesa_source.resolve()),
            '--compile-commands', str(args.compile_commands.absolute()), '--archive', str(args.archive.resolve()),
            '--llvm-ar', str(args.llvm_ar.resolve()), '--out', str(shard), '--objects-only', '--rebuild-all',
            '--object-shard-count', str(args.shard_count), '--object-shard-index', str(index),
            '--expected-base-sha256', args.expected_base_sha256]
        if args.dependency_report:
            command += ['--dependency-report', str(args.dependency_report.resolve())]
        for patch in patches:
            command += ['--patch', str(patch)]
        for define in args.define:
            command += ['--define', define]
        commands.append(command)
    controls.verify()
    (out / 'shard-plan.private.json').write_text(json.dumps(dict(commands=commands,
        shard_outputs=[p.relative_to(ROOT).as_posix() for p in shards],source_revision=revision), indent=2)+'\n')
    launch_free = enough_space(out.parent)
    require(source_revision() == revision, 'Source changed before shard launch')
    exits = launch_shards(commands, out, args.workers)
    controls.verify()
    require(source_revision() == revision, 'Downstream source revision changed during compilation')
    pieces, manifests, proofs = [], [], {}
    for index, shard in enumerate(shards):
        manifest = json.loads(controls.read(shard / 'manifest.private.json', 'completed-shard-manifest'))
        objects, checked = validate_shard(shard, manifest, partition(before, args.shard_count, index),
            index, args.shard_count, len(before), common)
        pieces.append(objects)
        manifests.append(manifest)
        for record in manifest['compiled_objects']:
            path = objects[key(record['member'])]
            controls.add(path, 'completed-shard-object')
            require(controls.sha256(path) == record['sha256'], 'Completed object changed before use')
        for path, value in checked.items():
            require(path not in proofs or proofs[path] == value, 'Shards disagree about shared inputs')
            proofs[path] = value
    objects = exact_union(before, pieces)
    enough_space(out.parent, args.archive.stat().st_size * 2 + 128 * 1024**2)
    consolidated = collect_sources(shards, out / 'source')
    archive = out / 'libvulkan_radeon.complete.a'
    controls.verify()
    replace_occurrences(args.archive, archive, objects, args.llvm_ar)
    after, verified_digest = verified_archive(archive, before, objects)
    for index, shard in enumerate(shards):
        validate_shard(shard, manifests[index], partition(before, args.shard_count, index),
            index, args.shard_count, len(before), common)
    controls.verify()
    require(source_revision() == revision, 'Downstream source changed before publication')
    require(file_digest(args.archive) == args.expected_base_sha256, 'Immutable original archive changed')
    verify_output_files(archive, verified_digest, out / 'source', consolidated)
    result = dict(schema='ps5-complete-mesa-archive-v1', **common, archive_sha256=verified_digest,
        rebuilt_members=[list(k) for k in before], changed_members=[list(k) for k in before if before[k] != after[k]],
        object_shard_count=args.shard_count, workers=args.workers, all_member_occurrences=len(before),
        ordered_layout_verified=True, every_member_matches_compiled_object=True,
        compiled_objects=[dict(member=list(k),sha256=file_digest(objects[k]),bytes=objects[k].stat().st_size) for k in before],
        source_overlay_sha256=consolidated,source_overlay_inventory_verified=True,
        shard_outputs=[p.relative_to(ROOT).as_posix() for p in shards],shard_manifests=manifests,
        shard_manifest_sha256=[file_digest(p/'manifest.private.json') for p in shards],
        shard_commands=commands,shard_exits=exits,verified_shard_inputs_sha256=proofs,
        preparer_control_inputs=controls.manifest(),disk_space_preflight_minimum_bytes=MIN_FREE_BYTES,
        disk_space_initial_free_bytes=initial_free,disk_space_before_launch_free_bytes=launch_free,
        source_checkout_modified=False,failed_old_objects_reused=False,application_relinked=False,
        profile_activated=False,console_execution=False,native_execution=False,CI=False)
    (out / 'manifest.private.json').write_text(json.dumps(result,indent=2)+'\n')
    controls.verify()
    for path, value in proofs.items():
        require(Path(path).is_file() and file_digest(path) == value, 'Shard input changed at publication boundary')
    require(source_revision() == revision and file_digest(args.archive) == args.expected_base_sha256,
            'Source or base archive changed at publication boundary')
    verify_output_files(archive, verified_digest, out / 'source', consolidated)
    print(json.dumps({k:result[k] for k in ['schema','archive_sha256','all_member_occurrences',
        'object_shard_count','workers','ordered_layout_verified','every_member_matches_compiled_object',
        'failed_old_objects_reused','console_execution','native_execution','CI']}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source','compile-commands','archive','llvm-ar','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--patch',type=Path,action='append',required=True)
    parser.add_argument('--define',action='append',default=[])
    parser.add_argument('--dependency-report',type=Path)
    parser.add_argument('--expected-base-sha256',required=True)
    parser.add_argument('--shard-count',type=int,choices=[2,3,4],default=2)
    parser.add_argument('--workers',type=int,choices=[1,2,3,4],default=2)
    prepare(parser.parse_args())
