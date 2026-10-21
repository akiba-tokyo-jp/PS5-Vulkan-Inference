# Completion snapshot correctness fix

This is a downstream fix to the PS5 winsys from
[mihawk-99/PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa), used by this
derivative of [PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan). It is
separate from the optional idle-query speed path.

## Race and conservative behavior

A poll samples submitted sequence N. Another CPU submission publishes N+1 and
the GPU writes its marker before the first poll reads it. Reconstructing that
new marker against N can wrap the low-32-bit subtraction into a false future
completion. This is a deterministic source-model finding, not a deliberately
faulted console result.

Re-read the submitted sequence after marker sampling. If it changed, return
only previously observed cached completion and allow a later bounded poll to
advance. The fix changes no marker packet, barrier, timeout, buffer lifetime,
or shader arithmetic.

## Evidence and source

The actual-function host harness reproduces five false completions in 24
injected schedules, including wrap boundaries. Both fixed variants pass all
24 and make progress on the next poll. The console did not execute 2^32
submissions or prove every possible interleaving.

The new performance comparison includes the fix on both arms and changes only
the optional cached-idle return. Five launch pairs and 30-minute-per-arm native
soaks passed exact minimal readbacks. MOSS output equality passed; LLM CPU
reference and strict tail acceptance remain separate failed/unproved gates.

Implementation is on [fix/ps5-completion-snapshot](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/fix/ps5-completion-snapshot).
See [archive preparation](../driver/mesa/README.md) and the
[full qualification report](experiments/submit-wait-qualification.md).
No code is enabled by this document, and no CI is used.
