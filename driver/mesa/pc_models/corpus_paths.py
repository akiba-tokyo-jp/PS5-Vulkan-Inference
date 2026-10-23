# SPDX-License-Identifier: MIT
"""Portable bounded names and contained paths for offline corpus artifacts."""
from pathlib import Path
import re
from build_checks import require


RESERVED={'con','prn','aux','nul',*(f'com{i}' for i in range(1,10)),*(f'lpt{i}' for i in range(1,10))}


def safe_component(value):
    return (type(value)==str and 1<=len(value)<=64 and
            re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*',value) is not None and
            not value.endswith(('.', ' ')) and value.split('.')[0].lower() not in RESERVED)


def case_output(root,identifier):
    require(safe_component(identifier),'Corpus ID must be one bounded safe portable component')
    root=Path(root).resolve()
    output=(root/identifier).resolve()
    require(output.parent==root and output.is_relative_to(root),'Resolved corpus output escapes staging')
    return output
