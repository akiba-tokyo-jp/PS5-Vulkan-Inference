# M06 count physical driver usage once

Patch [M06](../../driver/mesa/patches/m06-ps5-single-pool-budget.patch) fixes the
PS5 heap-info producer at Mesa
`1ba9874f478657ccf6da72ce55f0260164cc0bd0`. The generic APU budget consumers add
`allocated_vram` and `allocated_vram_vis`; the control assigns the same driver
count to both. The candidate reports that count only as CPU-visible usage and
reports physical pool occupancy only once. The default two logical heaps and
the existing optional unified-heap policy are unchanged. This is accounting,
not additional physical memory or an allocation-layout optimization.

The existing process aggregate remains assigned to the visible logical class;
this first fix does not invent per-import ownership or change logical class
selection. Imported application pages are not owned Direct allocations. M04
retains accounting when owned allocation cleanup fails, including unsuccessful
construction rollback. The global pool-occupancy query also captures memory
used outside these driver BO counters. An unavailable available-capacity query
remains zero available, conservatively treating a known pool as occupied.

The [actual-function CPU checker](../../driver/mesa/check_heap_budget.py)
reproduces the control's `D + D` result and passes 20,000 cases using the actual
PS5 heap query and the unchanged generic APU budget branches. Both two-heap and
unified layouts preserve one physical driver count, `budget >= usage`, and the
same total free-plus-owned relationship. These are synthetic capacity inputs;
they do not measure native available memory or imported-page pressure.

The final memory composition (runtime 0001 through 0008, M01/0009, M04/0010,
M08 and M06) rebuilt six translation units with fresh compiler dependency
inventories. Only those six archive occurrences changed, including
`radv_physical_device.c.o` and the five PS5 winsys units. Original pinned Mesa
and the pristine archive remain unchanged. Private build evidence is
`.local/memory-final-full-compile-001/manifest.private.json`; archive SHA-256:
`72ef32ddfce3bd29ac2b4479a4febe2046feed82e70788e306cfdef5e9cde9ea`.
CPU evidence is `.local/m06-cpu-001/result.private.json`.

The branch stacks explicitly on M05, M04, M01 and M08 as common controls;
the independent factor is the heap-query patch. Upstream notices and
[provenance](../../UPSTREAM.md) remain intact. No console access, native
execution, driver loading, deployment or CI occurred. Persistent caches remain
disabled. Native budget compatibility and application pressure behavior remain
pending later authorized qualification.
