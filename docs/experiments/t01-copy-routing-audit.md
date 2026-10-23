# T01 — PS5 copy/fill/update route and threshold audit

Disposition: route audit complete; keep thresholds unchanged. A crossover change
needs authorized target measurements, which this CPU/source-only audit cannot
supply. No route implementation, new backend, bandwidth or latency claim.

Pinned Mesa 1ba9874f478657ccf6da72ce55f0260164cc0bd0:
src/amd/vulkan/radv_constants.h:49–51 defines RADV_BUFFER_OPS_CS_THRESHOLD=4096
and RADV_BUFFER_UPDATE_THRESHOLD=1024. Selection lives in
src/amd/vulkan/meta/radv_meta_buffer.c.

| Operation / condition | Existing route |
| --- | --- |
| copy, general/compute, nonzero <4096 | CP-DMA unless sparse forces compute |
| copy, >=4096, src/dst/size all 4B aligned | compute, subject to preference |
| copy, >=4096, not all 4B aligned | CP-DMA unless sparse forces compute |
| fill, general/compute, nonzero <4096 | CP-DMA unless sparse forces compute |
| fill, >=4096, legal 4B VA and size | compute, subject to preference |
| update, nonzero <1024, non-transfer queue | inline CP WRITE_DATA |
| update, >=1024 | upload data, then normal copy route |
| update, transfer queue, any nonzero size | upload data, then transfer copy route |
| copy/fill, RADV_QUEUE_TRANSFER | generic SDMA route, not CP-DMA |
| zero-sized update | return before route selection |
| zero-sized ordinary copy/fill | no CP-DMA operation |

radv_prefer_compute_or_cp_dma uses size >=4096, with a GFX10+ dGPU override to
CP-DMA if either source or destination lacks DEVICE_LOCAL. On this PS5 profile
radv_ps5_describe_gpu sets has_dedicated_vram=false, so that slow-PCIe override is
INACTIVE; removing or changing it cannot improve this profile.
radv_is_compute_required forces compute for sparse source/destination only when
cp_dma_supports_sparse=false. ac_fill_feature_info in src/amd/common/ac_gpu_info.c
sets cp_dma_supports_sparse for GFX10+, including this profile; keep the generic
conditional rather than claiming every sparse copy must use compute.

get_copy_memory_pipeline uses 16-byte-per-invocation variant for size >=16 with
4-byte-aligned src/dst/size, otherwise byte-copy shader; get_fill_memory_pipeline
uses the 16-byte variant at size >=16, otherwise 4 bytes. These are shader variant
choices distinct from the 4096-byte route threshold.

Transfer-family reachability matters: radv_ps5_fill_info zeroes info
then supplies AMD_IP_GFX, with no SDMA IP/queues. radv_transfer_queue_enabled in
src/amd/vulkan/radv_physical_device.c:142 requires SDMA version, SDMA queues and
the experimental transfer-queue flag. Therefore the generic RADV_QUEUE_TRANSFER
SDMA branches above are not exposed by the inspected PS5 profile. The PS5 source
comment about a transfer family does not override that executable gate. Existing
compute queues on gfx use the graphics submission path; CP-DMA packets remain
command-processor DMA, not an independent asynchronous SDMA queue.

Required future matrix: boundary sizes 0/4/16/1020/1024/4092/4096, larger spans,
source/destination alignments and device-local/sparse/protected flags, including
upload overhead and pipeline-first-use versus warm costs. Preserve Vulkan copy
validity, legal fill/update alignments, hazard waits and cache behavior. Overlap
is not made legal by selecting another route. M04/M08 do not change thresholds.

Primary source is the public [pinned PS5 Mesa tree](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0).
Upstream notices and [provenance](../../UPSTREAM.md) remain intact. This audit
adds no runtime change. It performed source inspection only: no console access,
driver loading, native execution, deployment or CI. Persistent caches remain
disabled. Its branch retains the Q09/M05/M04/M01/M08/M06 common controls and the
earlier independent audit commits without claiming new native qualification.
