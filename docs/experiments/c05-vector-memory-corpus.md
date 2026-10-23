# C05: validate existing legal memory vector formation

Disposition: retain the current implementation; no missing generic vectorizer
is demonstrated. Pinned `radv_pipeline.c` already runs NIR vectorization before
and after memory lowering with the AMD legality callback, robustness modes and
bounds-checked access modes. The callback limits VMEM/SMEM sizes, alignment,
overfetch, swizzle boundaries and LDS sizes. A new blanket combine rule would
bypass existing protections without an attributed opportunity.

The manual CPU fixture executes the real linked NIR vectorizer and verbatim
extracted AMD callback for the GFX10.3/ACO compatibility target. On 2026-10-23:

| Shape | Loads before / after | NIR access byte set |
| --- | --- | --- |
| Adjacent aligned loads | 2 / 1 | Identical |
| Two-byte aligned 32-bit source loads | 2 / 1 | Identical |
| Volatile loads | 2 / 2 | Identical |
| Mutable loads separated by a memory barrier | 2 / 2 | Identical |
| Three-load robust tail | 3 / 1 | Identical |

The misaligned case legally uses smaller vector components; it is not assumed
to require scalar loads. Byte-set equality describes NIR accesses, not physical
bus transaction width, GPU page behavior or a Vulkan robustness conformance
result. There is no runtime speed or register-demand claim.

Reproduce: `check_memory_vectorize.py --mesa-source <pin> --host-build
<configured-host-build> --out <fresh-directory>`. Accepted private output:
`.local/c05-memory-final2`. Earlier fixture expectation failures are retained
locally and are not passing results. No patch/profile/default change, console
connection, native execution, application relink or CI; caches stay disabled.
