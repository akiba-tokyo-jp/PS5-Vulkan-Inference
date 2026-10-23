# SPDX-License-Identifier: MIT
"""Verify complete build boundaries and each compiler invocation's own inputs."""
from pathlib import Path
from build_checks import require
from build_provenance import file_digest


def verify_dependencies(snapshot, paths=None):
    selected=set(snapshot) if paths is None else {str(Path(path)) for path in paths}
    require(selected<=snapshot.keys(),'An uncaptured compiler dependency was selected')
    for name in sorted(selected):
        path=Path(name)
        require(path.is_file() and file_digest(path)==snapshot[name],
                'A compilation dependency changed: '+name)
    return len(selected)


def unit_paths(item, compiled, source, overlay, patched):
    paths=set(item['dependencies'])|{item['source'],compiled}
    paths.update(overlay/path for path in patched)
    for path in list(paths):
        if path.is_relative_to(source):
            copied=overlay/path.relative_to(source)
            if copied.is_file():
                paths.add(copied)
    return paths
