# C06: retain supported unpack/conversion lowering

Disposition: no new quantization-specific runtime rule demonstrated. NIR already
combines aligned signed/unsigned byte extracts and ACO supports the ordinary
bitfield, conversion and floating arithmetic path. A new accelerated dot flag
or format-specific rule is not warranted by Q4/Q8 storage alone.

The actual linked NIR corpus passed two dynamic algebraic byte-extract combines
and 10,752 constant-folded arithmetic cases on 2026-10-23. It exhausts all 256
packed-byte values for low/high signed or unsigned four-bit fields and signed
or unsigned eight-bit fields. Scale cases include positive/negative normal
values, positive/negative zero, infinity, the smallest F32 denormal and NaN.
Non-NaN results match the host reference bits, including signed zero; NaN
classification matches without asserting payload identity. Strict preserve and
no-contract controls are set on the constructed arithmetic.

This checks actual NIR arithmetic and an existing dynamic combine, not GPU
execution, full quantization formats, mixed-FMA costs, model quality or native
denorm behavior. No quantization format, rounding contract, accumulator precision
or instruction capability changes.

Reproduce: `check_quantized_unpack.py --host-build <configured-host-build>
--out <fresh-directory>`. Private output: `.local/c06-unpack`. Existing lowering
is the retained control; no new patch/profile/default, console connection,
application relink, native execution or CI, and caches remain disabled.
