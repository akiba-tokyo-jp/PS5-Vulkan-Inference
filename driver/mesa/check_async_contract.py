#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Inventory public queue contracts without opening a device or loading a driver."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from build_checks import require


def inspect(agc_header,source):
    header=agc_header.read_text(encoding='utf-8')
    platform=(source/'radv_ps5_platform.c').read_text(encoding='utf-8')
    cs=(source/'radv_ps5_cs.c').read_text(encoding='utf-8')
    winsys=(source/'radv_ps5_winsys.c').read_text(encoding='utf-8')
    symbols=sorted(set(re.findall(r'\b(sceAgc\w+)\s*\(',header)))
    required={'sceAgcInit','sceAgcDriverSubmitDcb','sceAgcSuspendPoint'}
    require(required<=set(symbols),'Public graphics contract differs; review the inventory')
    require('sceAgcDriverSubmitDcb(' in platform,'Graphics submission implementation is unavailable')
    require(re.search(r'if\s*\(submit->ip_type\s*!=\s*AMD_IP_GFX\)',cs),
            'Submission engine policy changed; review backend semantics')
    require(re.search(r'\.available_rings\s*=\s*0x1\b',winsys),
            'Physical ring declaration changed; review queue overlap claims')
    candidates=[name for name in symbols if re.search(r'Compute|Queue|SubmitAcb|SubmitCcb|MapCompute',name)]
    return dict(schema='ps5-public-async-contract-inventory-v1',header_sha256=hashlib.sha256(agc_header.read_bytes()).hexdigest(),
                declared_symbols=symbols,possible_compute_contract_symbols=candidates,
                source_policy='one serialized AGC DCB backend',native_async_backend_enabled=False,
                public_async_contract_complete=False,
                missing_contracts=['queue creation/destruction and ownership','compute submission descriptor and packet legality',
                    'cross-engine synchronization and cache visibility','GPU address and mapping lifetime','failure and teardown behavior'],
                hardware_async_absence_inferred=False,console_execution=False,driver_library_loaded=False,CI=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('agc-header','source','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    result=inspect(args.agc_header,args.source)
    require(not args.out.exists(),'Use a fresh output file')
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))
