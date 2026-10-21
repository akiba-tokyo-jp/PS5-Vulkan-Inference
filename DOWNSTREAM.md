# Downstream scope and maintenance

This is the inference-driver derivative of
[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan), with the source
chain recorded in [UPSTREAM.md](UPSTREAM.md). `origin` denotes this private
repository and `upstream` denotes the original PS5_Vulkan project.

## Responsibilities

The upstream project supplies the PS5 Vulkan foundation and its historical
graphics work. This downstream investigates shared RADV/winsys behavior for
MOSS Image and LLM clients. NIR/ACO instruction generation, GPU kernel math,
application graph policy, and OS/display integration are separate layers.

Current implementation work is isolated on the correctness and qualification
branches listed in [README.md](README.md). `main` carries documentation and
selected evidence; a document describing a patch does not enable it. The
idle completion fast path remains unadopted because quality and latency
acceptance are incomplete. See the [measured report](docs/experiments/submit-wait-qualification.md).

## What counts as evidence

Use separate labels for public specifications, source inspection, manual host
checks, upstream historical results, downstream console measurements, estimates,
and unknowns. Record failures without relaxing thresholds after measurement.
A reported Vulkan version, supported API, or successful compile is not full
conformance or model-quality proof.

Retain the original model, fixture, precision, application objects, and cache
conditions in a driver comparison. Static RADV updates require matched relinked
SELF artifacts. Preserve application-specific allocator members when replacing
a shared driver object. Never infer whole-inference acceleration from hot-loop
fence numbers or pool reservation from a nominal graphics-memory capacity.

## Development controls

- Keep one experimental factor per improvement branch and an immutable control.
- Start GPU verification with the minimal program; use real applications as
  subsequent regression tests.
- Keep only one GPU title active, verify its actual native owner, and wait for
  proven completion before releasing resources.
- On uncertain completion, retain resources for the ordinary title-close path;
  do not force-kill, reset the GPU, or manually free in-flight backing.
- Restore the saved original application and verify ready/idle state afterward.
- Keep GitHub Actions disabled. Do not invoke workflows, other CI, or `make ci`.

The current documentation rewrite performs no console work and changes no
driver, shader, application, firmware, or model. Raw logs, prompts, images,
credentials and their hashes, endpoints, model weights, and runtime binaries
stay outside published commits.
