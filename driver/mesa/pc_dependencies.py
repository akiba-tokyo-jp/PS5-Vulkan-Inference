# SPDX-License-Identifier: MIT
"""Conservative adjacent-barrier prototype and independent byte-range hazard oracle."""
import random
from build_checks import require


def dedup(trace):
    result = []
    for event in trace:
        # No access, alias change, queue/part boundary or image transition may intervene.
        if (event[0] == 'barrier' and result and result[-1] == event and
                event[1]['old_layout'] == event[1]['new_layout']):
            continue
        result.append(event)
    return result


def valid(trace):
    accesses = []
    barriers = []
    layout = 'general'
    for position, (kind, event) in enumerate(trace):
        if kind == 'barrier':
            if event['old_layout'] != layout:
                return False
            layout = event['new_layout']
            barriers.append((position, event))
        elif kind == 'access':
            if event['image'] and event['layout'] != layout:
                return False
            for before_position, before in accesses:
                overlaps = (before['physical'] == event['physical'] and
                            before['start'] < event['end'] and event['start'] < before['end'])
                if not overlaps or (before['mode'] == event['mode'] == 'R'):
                    continue
                covered = any(before_position < at < position and b['physical'] == event['physical'] and
                              b['start'] <= min(before['start'], event['start']) and
                              b['end'] >= max(before['end'], event['end']) and
                              before['mode'] in b['src_modes'] and event['mode'] in b['dst_modes'] and
                              before['queue'] == b['src_queue'] and event['queue'] == b['dst_queue'] and
                              before['stage'] in b['src_stages'] and event['stage'] in b['dst_stages']
                              for at, b in barriers)
                if not covered:
                    return False
            accesses.append((position, event))
    return True


def barrier(**changes):
    event = dict(physical=1, start=0, end=64, src_modes='RW', dst_modes='RW', src_queue=0, dst_queue=0,
                src_stages=('compute', 'copy', 'host'), dst_stages=('compute', 'copy', 'host'),
                old_layout='general', new_layout='general', part=0, generation=1)
    event.update(changes)
    return event


def access(mode, **changes):
    event = dict(physical=1, handle=1, start=0, end=64, mode=mode, queue=0, part=0,
                 stage='compute', image=False, layout='general')
    event.update(changes)
    return event


def check_model():
    rng = random.Random(0x704)
    original = candidate = 0
    for case in range(10000):
        trace = []
        for index in range(6):
            mode = 'RW'[rng.randrange(2)]
            trace.append(('access', access(mode, handle=1 + index % 2, part=index // 2)))
            if index != 5:
                b = barrier()
                trace += [('barrier', b), ('barrier', dict(b))]
                if index == 2:
                    trace.append(('part', dict(number=1)))
        result = dedup(trace)
        require(valid(trace) and valid(result), 'Adjacent candidate changed ordered semantics')
        original += sum(k == 'barrier' for k, _ in trace)
        candidate += sum(k == 'barrier' for k, _ in result)
    negative = 0
    # Identical bits are insufficient after intervening writes/reads, aliases,
    # host accesses, image layout changes or submission-part boundaries.
    for label, left, middle, right in [
        ('RAW', access('W'), access('W'), access('R')),
        ('WAR', access('R'), access('R'), access('W')),
        ('WAW', access('W'), access('W'), access('W')),
        ('alias', access('W', handle=1), access('W', handle=2), access('R', handle=1)),
        ('host', access('W'), access('W', stage='host'), access('R', stage='host')),
        ('multipart', access('W', part=0), access('W', part=1), access('R', part=2))]:
        b = barrier()
        trace = [('access', left), ('barrier', b), ('access', middle), ('barrier', dict(b)), ('access', right)]
        require(valid(trace) and not valid(trace[:3] + trace[4:]), 'Missing ' + label + ' counterexample')
        require(dedup(trace) == trace, 'Candidate crossed an access')
        negative += 1
    first = barrier(); first['new_layout'] = 'read'
    second = barrier(); second['old_layout'] = 'read'
    trace = [('access', access('W', image=True)), ('barrier', first),
             ('access', access('R', image=True, layout='read')), ('barrier', second),
             ('access', access('W', image=True))]
    require(valid(trace) and not valid(trace[:3] + trace[4:]), 'Image-transition counterexample missing')
    require(dedup(trace) == trace, 'Image transition removed')
    negative += 1
    rejected = 0
    for field, value in [('physical', 2), ('end', 32), ('src_modes', 'R'), ('dst_modes', 'W'),
                         ('src_queue', 1), ('dst_queue', 1), ('src_stages', ('copy',)),
                         ('dst_stages', ('host',))]:
        trace = [('access', access('W')), ('barrier', barrier(**{field: value})), ('access', access('R'))]
        require(not valid(trace), 'Mismatched dependency scope admitted: ' + field)
        rejected += 1
    boundaries = 0
    for kind in ['part', 'alias-generation', 'host-publication']:
        b = barrier()
        trace = [('barrier', b), (kind, dict(generation=2)), ('barrier', dict(b))]
        require(dedup(trace) == trace, 'Dedup crossed ' + kind)
        boundaries += 1
    return dict(ordered_trace_cohorts=10000, original_abstract_barriers=original,
                adjacent_candidate_barriers=candidate, unsafe_removal_counterexamples=negative,
                mismatched_scope_rejections=rejected, preserved_nonaccess_boundaries=boundaries,
                new_production_packet_saving_proved=False,
                oracle_boundary='Abstract dependency scopes; not a hardware cache or Vulkan conformance proof')
