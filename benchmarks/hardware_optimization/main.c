/* SPDX-License-Identifier: GPL-3.0-or-later
 * Reuse the native owner permit, failure retention, and ordinary-close harness.
 */
#define BENCH_QUALIFICATION_BODY "../hardware_optimization/hardware.inc"
#define BENCH_DEVICE_SETUP hardware_device_setup
#define BENCH_DISABLE_SHADER_CACHE 1
#include "../vulkan_qualification/main.c"
