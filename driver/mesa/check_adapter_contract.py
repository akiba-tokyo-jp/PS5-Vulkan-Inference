#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile and execute the actual adapter validator on the PC CPU only."""
import argparse
import json
from pathlib import Path
import subprocess

from build_checks import require

BODY = r'''
#include <stdio.h>
#include "radv_ps5_adapter.h"
#define CHECK(x) do { if (!(x)) return __LINE__; } while (0)
#ifdef RADV_PS5_ADAPTER_CHECKED_CLEANUP
static bool free_checked(struct radv_ps5_memory *memory) { (void)memory;return true; }
static bool unmap_checked(void *address, uint64_t bytes, bool reserve) { (void)address;(void)bytes;(void)reserve;return true; }
#endif
int main(void) {
 struct radv_ps5_adapter_contract good = {
  .abi=RADV_PS5_ADAPTER_ABI, .size=sizeof(good), .capabilities=RADV_PS5_ADAPTER_REQUIRED,
  .address32_hi=2, .page_bytes=16384, .gpu_address_bits=47,
#ifdef RADV_PS5_ADAPTER_CHECKED_CLEANUP
  .memory_free_checked=free_checked, .vrange_release_checked=free_checked,
  .memory_unmap_at_checked=unmap_checked,
#endif
 };
 CHECK(radv_ps5_adapter_compatible(&good));
 CHECK(!radv_ps5_adapter_compatible(NULL));
 struct radv_ps5_adapter_contract old = good;
 old.abi = 1; CHECK(!radv_ps5_adapter_compatible(&old));
 old = good; old.size--; CHECK(!radv_ps5_adapter_compatible(&old));
 old = good; old.address32_hi = 0; CHECK(!radv_ps5_adapter_compatible(&old));
 old = good; old.page_bytes = 4096; CHECK(!radv_ps5_adapter_compatible(&old));
 old = good; old.gpu_address_bits = 48; CHECK(!radv_ps5_adapter_compatible(&old));
 for (unsigned i=0; i<4; ++i) {
  old = good; old.capabilities &= ~(UINT64_C(1) << i);
  CHECK(!radv_ps5_adapter_compatible(&old));
 }
#ifdef RADV_PS5_ADAPTER_CHECKED_CLEANUP
 old=good;old.capabilities &= ~RADV_PS5_ADAPTER_CHECKED_CLEANUP;CHECK(!radv_ps5_adapter_compatible(&old));
 old=good;old.memory_free_checked=NULL;CHECK(!radv_ps5_adapter_compatible(&old));
 old=good;old.vrange_release_checked=NULL;CHECK(!radv_ps5_adapter_compatible(&old));
 old=good;old.memory_unmap_at_checked=NULL;CHECK(!radv_ps5_adapter_compatible(&old));
 puts("{\"actual_adapter_cases\":15,\"GPU_calls\":0}");
#else
 puts("{\"actual_adapter_cases\":11,\"GPU_calls\":0}");
#endif
 return 0;
}
'''


def main(args):
    require(not args.out.exists(), 'Use a fresh output directory')
    args.out.mkdir(parents=True)
    fixture = args.out / 'adapter.c'
    fixture.write_text(BODY)
    executable = args.out / 'adapter.exe'
    compile_result = subprocess.run([str(args.clang), '-std=c11', '-O2', '-Wall',
                                    '-Wextra', '-Werror', '-I' + str(args.header.parent),
                                    str(fixture), '-o', str(executable)], capture_output=True)
    (args.out / 'compile.private.log').write_bytes(compile_result.stdout + compile_result.stderr)
    require(compile_result.returncode == 0, compile_result.stderr.decode(errors='replace'))
    execution = subprocess.run([str(executable)], capture_output=True)
    require(execution.returncode == 0, 'The actual adapter validator rejected a host fixture')
    result = json.loads(execution.stdout)
    result.update(console_execution=False, CI=False)
    (args.out / 'result.private.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['header', 'clang', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    main(parser.parse_args())
