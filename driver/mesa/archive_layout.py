# SPDX-License-Identifier: MIT
"""Ordered archive member-name/occurrence guards for manual preparation."""
from collections.abc import Mapping
from build_checks import require


def ordered_member_keys(inventory):
    require(isinstance(inventory,Mapping) or type(inventory) in (list,tuple),
            'Archive layout needs an ordered mapping or member-key sequence')
    keys=list(inventory)
    occurrences={}
    for key in keys:
        require(type(key)==tuple and len(key)==2,'Invalid archive member key')
        name,occurrence=key
        require(type(name)==str and name and type(occurrence)==int and
                occurrence==occurrences.get(name,0),
                'Archive occurrences must preserve their parsed order')
        occurrences[name]=occurrence+1
    return keys


def require_same_member_layout(before,after):
    """Compare order and occurrence identity, independently of member contents.

    Member hashes and authorized replacements remain the caller's separate
    invariants. A dict_keys equality is insufficient because it compares sets.
    """
    require(ordered_member_keys(before)==ordered_member_keys(after),
            'Archive member order, names, or occurrence layout changed')
