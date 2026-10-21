#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual numerical checks of confidence calculations, without console or CI."""
import math
from analyze_tails import compare, t_quantile

for degrees,expected in [(1,12.7062047361747),(4,2.7764451051978),(14,2.1447866879178)]:
    assert math.isclose(t_quantile(.975,degrees),expected,rel_tol=1e-12)

def arm(index,ratio,prefix):
    distribution={'median':100*ratio,'p95':100*ratio}
    record={'input_sha256':prefix+str(index),'fence_poll_per_call_equivalent_ns':distribution}
    for group,keys in [('dispatch',['0','1','2']),('copies',['1','16','128','512']),('reference_gemm',['0','1','2'])]:
        record[group]={key:{metric:distribution for metric in ['wall_ns','gpu_ns']} for key in keys}
    return record

control=[arm(i,1,'A') for i in range(15)]
for ratio,expected in [(1.02,'noninferior'),(1.08,'regression')]:
    result=compare(control,[arm(i,ratio,'B') for i in range(15)])
    assert len(result['metrics'])==42
    for row in result['metrics']:
        assert math.isclose(row['paired_geometric_change_percent'],(ratio-1)*100,abs_tol=1e-10)
        assert row['simultaneous_noninferior_within_5_percent']==(expected=='noninferior')
        assert row['simultaneous_regression_above_5_percent']==(expected=='regression')
noisy=compare(control,[arm(i,.75 if i%2 else 1.3,'B') for i in range(15)])
assert all(not row['simultaneous_noninferior_within_5_percent'] and not row['simultaneous_regression_above_5_percent'] for row in noisy['metrics'])
actual_orders=['BA' if i%4 in (1,2) else 'AB' for i in range(15)]
assert compare(control,[arm(i,1,'B') for i in range(15)],orders=actual_orders)['orders']==actual_orders
print('Student t reference quantiles and non-inferior/regression/inconclusive numerical cases passed; CI not started.')
