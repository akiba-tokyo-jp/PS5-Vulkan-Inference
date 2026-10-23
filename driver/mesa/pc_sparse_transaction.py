# SPDX-License-Identifier: MIT
"""Executable page-map transaction prototype with conservative failure retention."""
from dataclasses import dataclass
import random
from build_checks import require


@dataclass(frozen=True)
class Bind:
    start: int
    size: int
    memory: int | None
    offset: int
    flags: int = 0


def coalesce(binds):
    merged = []
    for bind in binds:
        require(bind.start >= 0 and bind.size > 0 and bind.start + bind.size < (1 << 64), 'Invalid range')
        require(bind.offset >= 0 and bind.offset + bind.size < (1 << 64), 'Invalid backing range')
        if merged:
            old = merged[-1]
            if (not bind.flags and not old.flags and old.memory == bind.memory and
                    old.start + old.size == bind.start and
                    (bind.memory is None or old.offset + old.size == bind.offset)):
                merged[-1] = Bind(old.start, old.size + bind.size, old.memory, old.offset)
                continue
        merged.append(bind)
    return merged


class Mapping:
    def __init__(self, pages):
        self.pages = list(pages)
        self.faulted = False
        self.retained = set()

    def apply(self, binds, fail_at=None, restore_fail_at=None):
        require(not self.faulted, 'Faulted mapping cannot be changed or reused')
        # Validate the complete plan before the first observable mapping change.
        for bind in binds:
            require(0 <= bind.start and bind.size > 0 and bind.start + bind.size <= len(self.pages),
                    'Range outside reservation')
            require(bind.offset >= 0 and bind.offset + bind.size < (1 << 64), 'Invalid backing range')
        journal = []
        count = 0
        for bind in binds:
            for delta in range(bind.size):
                page = bind.start + delta
                journal.append((page, self.pages[page]))
                # A service can change a page and still return failure; journal before use.
                self.pages[page] = None if bind.memory is None else (bind.memory, bind.offset + delta)
                count += 1
                if count == fail_at:
                    for restored, (index, old) in enumerate(reversed(journal), 1):
                        if restored == restore_fail_at:
                            self.faulted = True
                            self.retained.update(value[0] for _, value in journal if value is not None)
                            self.retained.update(value[0] for value in self.pages if value is not None)
                            self.retained.update(b.memory for b in binds if b.memory is not None)
                            return False
                        self.pages[index] = old
                    return False
        return True


def check_model():
    rng = random.Random(0x507)
    success = forward_failures = restore_failures = 0
    original = [(7, page) for page in range(32)]
    for case in range(2000):
        memory = rng.randrange(4)
        binds = [Bind(i, 1, memory if (case + i) % 5 else None, i, (case + i) % 7 == 0)
                 for i in range(8)]
        # Extra overlapping write must keep order and previous binding identity.
        binds += [Bind(3, 2, 5, 10), Bind(16, 2, None, 0)]
        expected = list(original)
        for b in binds:
            for p in range(b.size):
                expected[b.start + p] = None if b.memory is None else (b.memory, b.offset + p)
        candidate = coalesce(binds)
        for selection in (binds, candidate):
            transaction = Mapping(original)
            require(transaction.apply(selection) and transaction.pages == expected, 'Ordered map oracle mismatch')
            success += 1
            for fail_at in range(1, 13):
                transaction = Mapping(original)
                require(not transaction.apply(selection, fail_at=fail_at) and transaction.pages == original,
                        'Partial mapping did not restore exact prior map')
                forward_failures += 1
                if case < 20:
                    for restore_at in range(1, fail_at + 1):
                        transaction = Mapping(original)
                        require(not transaction.apply(selection, fail_at, restore_at) and transaction.faulted,
                                'Failed rollback did not latch fault')
                        require(7 in transaction.retained and 5 in transaction.retained,
                                'Old/new physical owners were not retained')
                        try:
                            transaction.apply([])
                        except ValueError:
                            pass
                        else:
                            raise RuntimeError('Faulted mapping accepted another transaction')
                        restore_failures += 1
    require(len(coalesce([Bind(i, 1, 1, i) for i in range(16)])) == 1, 'Adjacent candidate did not coalesce')
    require(len(coalesce([Bind(0, 1, 1, 0), Bind(1, 1, 1, 1, 1)])) == 2, 'Metadata boundary crossed')
    for invalid in (Bind(31, 2, 1, 0), Bind(0, 0, 1, 0), Bind(0, 1, 1, (1 << 64) - 1)):
        transaction = Mapping(original)
        try:
            transaction.apply([Bind(0, 1, 1, 0), invalid])
        except ValueError:
            require(transaction.pages == original, 'Invalid late bind mutated prior mappings')
        else:
            raise RuntimeError('Invalid plan admitted')
    return dict(successful_map_comparisons=success, partial_failure_rollbacks=forward_failures,
                rollback_failure_retention_cases=restore_failures, adjacent_opaque_calls_before=16,
                adjacent_opaque_calls_candidate=1, invalid_plan_atomic_rejections=3,
                production_journal_available=False)
