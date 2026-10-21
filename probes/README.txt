PS5 Vulkan Inference: inherited probe definitions

This repository derives from mihawk-99/PS5_Vulkan:
https://github.com/mihawk-99/PS5_Vulkan
See ../UPSTREAM.md for the imported revision and original authorship.

These definitions belong to the inherited hardware-probe harness. The selected
native build packages them under the title's probes directory; some loader
contexts also expose a download-directory override. Follow the exact build and
loader contract, not a title ID copied from an older run.

A queue or shader file is not an instruction to execute it automatically.
Inspect known fault/refusal status, verify one idle native owner and matching
artifacts, and use bounded readback tests only in the authorized scope. The
documentation rewrite performs no console operation and runs no CI.

Original probe detail:
https://github.com/mihawk-99/PS5_Vulkan/blob/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed/probes/README.txt
