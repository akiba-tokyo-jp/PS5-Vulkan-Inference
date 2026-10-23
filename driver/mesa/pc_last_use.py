# SPDX-License-Identifier: MIT
"""Bounded closed-world BO attribution prototype, deliberately not driver code.

Unknown shader addresses, stale handles, graph cycles or budget exhaustion fall
back to the global submission bound. No GPU address discovery is assumed.
"""
import random
from build_checks import require


class Ledger:
    def __init__(self, resources, limit=64):
        self.resources = resources
        self.limit = limit
        self.last = {}
        self.global_last = 0
        self.submitted = 0
        self.faulted = False
        self.quarantined = set()

    def submit(self, graph, primary, accepted=True):
        require(not self.faulted, 'Faulted ledger rejects new submission')
        sequence = self.submitted + 1
        uses, stack = set(), set()
        visited = 0
        unknown = False

        def walk(command):
            nonlocal visited, unknown
            if command in stack or command not in graph:
                unknown = True
                return
            stack.add(command)
            for operation in graph[command]:
                visited += 1
                if visited > self.limit:
                    unknown = True
                    break
                if operation[0] == 'call':
                    walk(operation[1])
                elif operation[0] == 'use':
                    bo = self.resources.get(operation[1])
                    if bo is None or bo['generation'] != operation[2]:
                        unknown = True
                    else:
                        uses.add(bo['physical'])
                elif operation[0] == 'bda':
                    address, size = operation[1:]
                    matching = [bo for bo in self.resources.values()
                                if size > 0 and address >= bo['va'] and
                                address + size <= bo['va'] + bo['size'] and address + size < (1 << 64)]
                    if not matching:
                        unknown = True
                    uses.update(bo['physical'] for bo in matching)
                else:
                    unknown = True
            stack.remove(command)

        walk(primary)
        if not accepted:
            self.faulted = True
            self.quarantined.update(bo['physical'] for bo in self.resources.values())
            return None
        self.submitted = sequence
        if unknown or len(uses | self.last.keys()) > self.limit:
            self.global_last = sequence
        else:
            for physical in uses:
                self.last[physical] = sequence
        return sequence

    def target(self, handle):
        return max(self.global_last, self.last.get(self.resources[handle]['physical'], 0))

    def can_release(self, handle, completed):
        return not self.faulted and completed >= self.target(handle)


def check_model():
    rng = random.Random(0xBDA03)
    resources = {i: dict(physical=i // 2, va=0x10000 + i * 0x1000, size=0x1000, generation=1)
                 for i in range(32)}
    operations = comparisons = fallbacks = 0
    for cohort in range(10000):
        ledger = Ledger(resources)
        reference = {i: 0 for i in range(16)}
        for sequence in range(1, 9):
            direct, secondary, addresses = [rng.randrange(32) for _ in range(3)]
            graph = {'primary': [('use', direct, 1), ('call', 'secondary')],
                     'secondary': [('use', secondary, 1), ('bda', resources[addresses]['va'] + 16, 128)]}
            unknown = (cohort + sequence) % 17 == 0
            if unknown:
                graph['secondary'].append(('shader-generated-address',))
            require(ledger.submit(graph, 'primary') == sequence, 'Accepted sequence mismatch')
            # Independent expansion: these generated programs have three explicit leaves.
            for physical in (range(16) if unknown else {direct // 2, secondary // 2, addresses // 2}):
                reference[physical] = sequence
            for handle in range(32):
                require(ledger.target(handle) == reference[handle // 2], 'Alias/last-use mismatch')
                completed = rng.randrange(sequence + 1)
                require(ledger.can_release(handle, completed) == (reference[handle // 2] <= completed),
                        'Premature resource release')
                comparisons += 1
            operations += 4
            fallbacks += unknown
    negative = 0
    for graph in [ {'p': [('call', 'p')]}, {'p': [('call', 'missing')]},
                   {'p': [('use', 0, 2)]}, {'p': [('bda', (1 << 64) - 8, 64)]},
                   {'p': [('use', 0, 1)] * 65}, {'p': [('bda', 1, 8)]} ]:
        ledger = Ledger(resources)
        ledger.submit(graph, 'p')
        require(all(ledger.target(i) == 1 for i in resources), 'Incomplete attribution did not fall back')
        negative += 1
    ledger = Ledger(resources)
    require(ledger.submit({'p': [('use', 0, 1)]}, 'p', accepted=False) is None and ledger.submitted == 0,
            'Ambiguous submission published a sequence')
    require(all(not ledger.can_release(i, 1 << 63) for i in resources) and len(ledger.quarantined) == 16,
            'Fault did not retain complete resource graph')
    negative += 1
    # A concrete trace-reader opportunity exists in this closed-world scenario.
    ledger = Ledger(resources)
    ledger.submit({'p': [('use', 0, 1)]}, 'p')
    for _ in range(99):
        ledger.submit({'p': [('use', 2, 1)]}, 'p')
    require(ledger.target(0) == 1 and ledger.submitted == 100, 'Narrow diagnostic consumer lost benefit')
    return dict(programs=10000, accepted_submissions=80000, attribution_operations=operations,
                alias_release_comparisons=comparisons, unknown_address_fallbacks=fallbacks,
                negative_cases=negative, diagnostic_consumer_bound=1, global_consumer_bound=100,
                production_BDA_coverage=False, runtime_tracking_justified=False)
