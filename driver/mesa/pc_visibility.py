# SPDX-License-Identifier: MIT
"""Visibility proof prototype: explicit ownership, epochs and cache-line versions."""
import random
from build_checks import require


def line_set(start, size):
    require(0 <= start < (1 << 64) and 0 <= size and start + size < (1 << 64), 'Wrapped cache range')
    return set(range(start // 64, (start + size - 1) // 64 + 1)) if size else set()


def batch(requests):
    """Only frozen, same-publication CPU command writes may share line work.

    Fences remain around every original request, even an all-duplicate request.
    This deliberately does not batch GPU-to-CPU invalidation or mapped aliases.
    """
    if not requests:
        return []
    identity = requests[0]['owner'], requests[0]['generation'], requests[0]['publication']
    seen, result = set(), []
    for request in requests:
        require((request['owner'], request['generation'], request['publication']) == identity,
                'Different mapping generation or publication')
        require(request['kind'] == 'private-command' and request['frozen'] and
                request['direction'] == 'cpu-to-gpu', 'Unproved visibility class')
        lines = line_set(request['start'], request['size'])
        require(0 <= request['start'] and request['start'] + request['size'] <= request['extent'],
                'Outside owned mapping')
        result.append(('fence', sorted(lines - seen), 'fence') if lines else ())
        seen |= lines
    require(len(seen) <= 128 and len(requests) <= 16, 'Bounded batching metadata exceeded')
    return result


def check_model():
    rng = random.Random(0x702)
    cohorts = dirty_checks = rejected = 0
    original_lines = candidate_lines = fences = 0
    for cohort in range(10000):
        requests = []
        memory = [-1] * 512
        cpu = [-1] * 512
        expected = [-1] * 512
        for index in range(8):
            start = rng.randrange(400)
            size = rng.randrange(1, 64)
            for byte in range(start, start + size):
                cpu[byte] = expected[byte] = cohort * 8 + index
            requests.append(dict(owner=1, generation=1, publication=cohort, kind='private-command', frozen=True,
                                 direction='cpu-to-gpu', start=start, size=size, extent=512))
        plan = batch(requests)
        for request, entry in zip(requests, plan):
            original_lines += len(line_set(request['start'], request['size']))
            if entry:
                fences += 2
                candidate_lines += len(entry[1])
                for line in entry[1]:
                    memory[line * 64:(line + 1) * 64] = cpu[line * 64:(line + 1) * 64]
        require(memory == expected, 'Published bytes differ from last CPU writes')
        dirty_checks += len(memory)
        cohorts += 1
    base = dict(owner=1, generation=1, publication=1, kind='private-command', frozen=True,
                direction='cpu-to-gpu', start=0, size=64, extent=512)
    for field, value in [('owner', 2), ('generation', 2), ('publication', 2), ('kind', 'imported'),
                         ('kind', 'placed-alias'), ('direction', 'gpu-to-cpu'), ('frozen', False),
                         ('start', 500), ('size', 1 << 64)]:
        try:
            batch([base, dict(base, **{field: value})])
        except ValueError:
            rejected += 1
        else:
            raise RuntimeError('Unproved batching admitted')
    # A repeated CPU poll can observe a new GPU write. Dedup across polls is wrong.
    memory_value, cpu_value = 1, 1
    memory_value = 2
    require(cpu_value != memory_value, 'Counterexample lost')
    cpu_value = memory_value
    require(cpu_value == 2, 'Per-poll invalidation is required')
    return dict(publication_cohorts=cohorts, byte_visibility_comparisons=dirty_checks,
                original_line_operations=original_lines, batched_line_operations=candidate_lines,
                retained_fences=fences, rejected_classes_or_ranges=rejected,
                cross_poll_dedup_counterexamples=1, actual_callsite_has_multiple_frozen_requests=False)
