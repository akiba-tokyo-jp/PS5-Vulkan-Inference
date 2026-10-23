# C04 follow-up: finite translation-unit and aliasing boundary

Branch `pc-next/c04-aliasing-boundary` stacks on `4456b0f`.
This check corrects the earlier evolving fixture's tentative aliasing attribution.
It does not infer a native bug from a host-only failure or require a global flag.

Two installed Clang 23.1.3 toolchains (MSYS and llvm-mingw) compile O2/O3,
strict/non-strict aliasing, and single/split translation units: sixteen arms.
All sixteen pass the complete 2,496-case chooser corpus, totaling 39,936
chooser executions. The split arrangement puts verbatim Vulkan subgroup policy
and pNext lookup in their own object while the chooser constructs its pNext in
the calling object, matching the relevant production boundary. No LTO is used.
The actual native `radv_shader.c` compile command has O2, no
`-fno-strict-aliasing`, and no `-flto`.

The maintained checker has also been restored to default host flags and passes
another 2,496 cases. Thus the earlier failure is not reproduced by this finite
controlled matrix, including the production-like default-alias split. Its log
remains preserved, but a required flag or generic production UB is not
established. No runtime patch or build requirement is warranted by these data.
This is a finite compiler/translation-unit boundary, not native qualification or
a promise that every future compiler/inlining combination is correct.

Reproduce `check_wave_alias_boundary.py` with the full-chooser paths, repeated
`--compiler <host compiler>`, and `--optimization O2` or `O3`; outputs must be
fresh. Both objects link to the same existing host NIR libraries. Machine records
retain compiler hashes/versions and per-arm results. Private outputs are listed
in the JSON companion. No PS5, native execution, network, application changes,
CI, cache enablement or new driver rule.
