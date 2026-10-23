# SPDX-License-Identifier: MIT
"""Pinned patch lifecycle, dependency and conflict validation for offline builds."""
import argparse
import hashlib
import json
from pathlib import Path

from build_checks import require
from build_idle_marker import PIN


def validate(registry, directory, names):
    require(registry.get('schema') == 'ps5-patch-lifecycle-v1' and registry.get('mesa_pin') == PIN,
            'The patch registry does not match the pinned Mesa source')
    require(len(names) == len(set(names)), 'A patch cannot appear twice')
    items = registry['patches']
    require(set(names) <= set(items), 'An unregistered patch needs a reviewed lifecycle entry')
    visiting, complete = set(), set()

    def visit(name):
        require(name in items, 'Unknown patch prerequisite')
        require(name not in visiting, 'Patch dependency cycle')
        if name in complete:
            return
        visiting.add(name)
        for parent in items[name]['requires']:
            visit(parent)
        visiting.remove(name)
        complete.add(name)

    for name in items:
        visit(name)
    selected = set()
    for name in names:
        item = items[name]
        relative = Path(name)
        require(relative.name == name and relative.suffix == '.patch', 'Invalid patch registry path')
        require(set(item['requires']) <= selected, 'A prerequisite is absent or appears after its dependent')
        require(not (set(item.get('conflicts', [])) & set(names)), 'Conflicting patch mechanisms selected')
        require(set(item.get('required_followups', [])) <= set(names),
                'A required correctness follow-up is absent from this patch selection')
        require(item['offline_status'] in ['passed', 'pending'] and
                item['native_status'] in ['historical-bounded', 'prohibited-pending'],
                'Each patch needs separate offline and native status')
        path = directory / name
        require(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'],
                'A patch differs from its reviewed lifecycle digest')
        selected.add(name)
    return [dict(name=name, **items[name]) for name in names]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', type=Path, default=Path(__file__).with_name('patch_lifecycle.json'))
    parser.add_argument('--patch', action='append', required=True)
    args = parser.parse_args()
    value = json.loads(args.registry.read_text())
    result = validate(value, args.registry.parent / 'patches', args.patch)
    print(json.dumps(dict(selected=result, console_execution=False, CI=False), indent=2))
