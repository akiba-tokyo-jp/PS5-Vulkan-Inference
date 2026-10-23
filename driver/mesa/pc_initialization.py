# SPDX-License-Identifier: MIT
"""Class-specific byte coverage prototype; required BO zeroing is never waived."""
import random
from build_checks import require


class PrivateSpan:
    def __init__(self, size, generation, retirement, kind='private-command'):
        self.data = bytearray([0xa5] * size)
        self.coverage = set()
        self.generation = generation
        self.retirement = retirement
        self.kind = kind
        self.failed = False
        self.published = False
        self.acquired = False

    def acquire(self, completed):
        require(not self.failed and not self.acquired and completed >= self.retirement,
                'Unretired/failed storage cannot be overwritten')
        self.acquired = True

    def write(self, start, data, generation):
        require(self.acquired and not self.failed and not self.published and generation == self.generation,
                'Invalid write generation/state')
        require(0 <= start and start + len(data) <= len(self.data), 'Out-of-range initialization')
        self.data[start:start + len(data)] = data
        self.coverage.update(range(start, start + len(data)))

    def publish_without_zero(self, completed, flushed, success=True):
        require(self.kind == 'private-command', 'External/ordinary/sparse storage cannot use this policy')
        require(self.acquired and not self.failed and completed >= self.retirement, 'Unretired/failed storage retained')
        require(self.coverage == set(range(len(self.data))) and flushed, 'Incomplete overwrite/publication')
        if not success:
            self.failed = True
            return False
        self.published = True
        return True

    def fail(self):
        self.failed = True
        self.published = False


def check_model():
    rng = random.Random(0x703)
    bytes_checked = rejected = failures = 0
    for cycle in range(10000):
        size = 1 + rng.randrange(256)
        span = PrivateSpan(size, cycle, cycle)
        span.acquire(cycle)
        reference = bytearray(size)
        at = 0
        while at < size:
            count = min(1 + rng.randrange(32), size - at)
            data = bytes(rng.randrange(256) for _ in range(count))
            span.write(at, data, cycle)
            reference[at:at + count] = data
            at += count
        require(span.publish_without_zero(cycle, True) and span.data == reference, 'Full overwrite differs from zero-then-write control')
        bytes_checked += size
    for kind in ['ordinary-GTT', 'ZERO_VRAM', 'imported', 'placed-alias', 'sparse', 'replay-visible']:
        span = PrivateSpan(8, 1, 1, kind)
        span.acquire(1)
        span.write(0, bytes(8), 1)
        try:
            span.publish_without_zero(1, True)
        except ValueError:
            rejected += 1
        else:
            raise RuntimeError('Required/external class admitted')
    for condition in ['hole', 'unflushed', 'unretired', 'failed']:
        span = PrivateSpan(8, 1, 2)
        if condition == 'unretired':
            before = bytes(span.data)
            try:
                span.acquire(1)
            except ValueError:
                require(bytes(span.data) == before and not span.coverage, 'Unretired storage was overwritten')
                rejected += 1
                continue
            raise RuntimeError('Unretired storage acquired')
        span.acquire(2)
        span.write(0, b'1234567' if condition == 'hole' else b'12345678', 1)
        if condition == 'failed':
            span.fail()
        try:
            span.publish_without_zero(1 if condition == 'unretired' else 2, condition != 'unflushed')
        except ValueError:
            rejected += 1
        else:
            raise RuntimeError('Unsafe initial access admitted')
    for cut in range(1, 17):
        span = PrivateSpan(16, 1, 1)
        span.acquire(1)
        span.write(0, bytes(cut), 1)
        span.fail()
        require(not span.published and span.failed and len(span.data) == 16, 'Failure released or exposed storage')
        failures += 1
    span = PrivateSpan(8, 1, 1)
    span.acquire(1)
    span.write(0, bytes(8), 1)
    require(not span.publish_without_zero(1, True, success=False) and span.failed and not span.published,
            'Failed publication exposed initialized storage')
    failures += 1
    span = PrivateSpan(8, 2, 1)
    span.acquire(1)
    try:
        span.write(0, bytes(8), 1)
    except ValueError:
        rejected += 1
    else:
        raise RuntimeError('Stale clean generation admitted')
    return dict(full_overwrite_cycles=10000, byte_comparisons=bytes_checked,
                rejected_classes_or_states=rejected, partial_initialization_failure_cases=failures,
                newly_eliminable_production_BO_clears=0, existing_private_command_policy_retained=True)
