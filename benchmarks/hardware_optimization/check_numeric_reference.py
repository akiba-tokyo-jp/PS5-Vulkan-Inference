#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Manually check the actual fixture reference against host fmaf; no GPU/CI."""
import argparse
from pathlib import Path
import subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--clang',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
helpers=(Path(__file__).parent/'numeric.inc').read_text().split('static void hw_numeric_inputs')[0]
source='''#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
'''+helpers+r'''
int main(void) {
    const uint16_t multipliers[]={0x3c00,0,0xbc00,0x3800,1,0x0400,0x7bff,0x3c01};
    const uint32_t accumulators[]={0,0x80000000,0x3f800000,0xbf800000,0x00800000,0x80800000,0x477fe000,0xc77fe000};
    uint64_t count=0;
    for(unsigned i=0;i<65536;i++) for(unsigned m=0;m<8;m++) for(unsigned c=0;c<8;c++) {
        float acc;memcpy(&acc,&accumulators[c],4);
        uint32_t x=hw_float_bits(hw_mixed_reference((uint16_t)i,multipliers[m],acc));
        uint32_t y=hw_float_bits(fmaf(hw_half_float((uint16_t)i),hw_half_float(multipliers[m]),acc));
        if ((x&0x7fffffff)>0x7f800000 && (y&0x7fffffff)>0x7f800000) { count++;continue; }
        if (x!=y) { printf("FAIL half=%x multiplier=%u accumulator=%u actual=%x reference=%x\n",i,m,c,x,y);return 1; }
        count++;
    }
    printf("PASS reference_fmaf_comparisons=%llu NaN_payloads_excluded=1\n",(unsigned long long)count);
    return 0;
}
'''
src=a.out/'check.c';exe=a.out/'check.exe';src.write_text(source)
subprocess.run([str(a.clang),'-O2','-fno-fast-math','-ffp-contract=off',str(src),'-o',str(exe),'-lm'],check=True)
subprocess.run([str(exe.resolve())],check=True)
