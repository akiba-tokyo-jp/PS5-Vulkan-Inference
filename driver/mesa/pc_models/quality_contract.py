# SPDX-License-Identifier: MIT
"""Shared-driver corpus and precision gates, independent of client model names."""
import math
import re
from pathlib import PurePosixPath
from pc_models.queue_contract import AdmissionError
from pc_models.corpus_paths import safe_component


KINDS={'gemm-fp32','gemm-fp16-fp32','synthetic-q4-matvec','reduce-u32','strided-u32'}


def require(value,message):
    if not value: raise AdmissionError(message)


def quality(reference,candidate,max_abs=0.0001,max_nrmse=0.00001):
    require(len(reference)==len(candidate) and 0<len(reference)<=1024*1024,'Quality extent mismatch')
    require(all(math.isfinite(x) for x in reference+candidate),'Nonfinite numerical output')
    require(0<=max_abs<=0.0001 and 0<=max_nrmse<=0.00001,'Unreviewed precision relaxation')
    errors=[a-b for a,b in zip(reference,candidate)]
    absolute=max(abs(x) for x in errors)
    error_power=0
    if not math.isfinite(absolute):
        # Finite inputs can have an overflowing difference. Half-differences
        # retain its norm exponent without constructing an infinite operand.
        errors=[a/2-b/2 for a,b in zip(reference,candidate)]
        error_power=1
    error_scale=max(abs(x) for x in errors)
    reference_scale=max(abs(x) for x in reference)
    if not reference_scale:
        nrmse=0.0 if not error_scale else math.inf
    elif not error_scale:
        nrmse=0.0
    else:
        error_factor=math.sqrt(math.fsum((x/error_scale)**2 for x in errors))
        reference_factor=math.sqrt(math.fsum((x/reference_scale)**2 for x in reference))
        error_mantissa,error_exponent=math.frexp(error_scale)
        reference_mantissa,reference_exponent=math.frexp(reference_scale)
        try:
            nrmse=math.ldexp(error_mantissa*error_factor/(reference_mantissa*reference_factor),
                            error_exponent-reference_exponent+error_power)
        except OverflowError:
            nrmse=math.inf
    return dict(max_abs=absolute,NRMSE=nrmse,passed=absolute<=max_abs and nrmse<=max_nrmse,
                independent_CPU_reference=True)


def admit_quality(reference,candidate,GPU_AB_exact=False,**limits):
    result=quality(reference,candidate,**limits)
    result['GPU_AB_exact']=GPU_AB_exact
    require(result['passed'],'GPU A/B agreement cannot override an independent CPU quality failure')
    return result


def validate_corpus(corpus):
    require(corpus.get('schema')=='ps5-independent-driver-corpus-v1','Unknown corpus schema')
    require(corpus.get('pipeline_persistence')=='disabled','Persistent cache admission is separate')
    require(corpus.get('synthetic_quantization_is_ggml_q4_0') is False,'Synthetic quantization must not claim GGML format compatibility')
    cases=corpus.get('cases',[])
    identifiers=[item.get('id') for item in cases]
    require(0<len(cases)<=1024 and all(safe_component(x) for x in identifiers) and len(set(identifiers))==len(cases),'Invalid corpus identity inventory')
    require({item.get('kind') for item in cases}==KINDS,'Independent arithmetic/memory/precision coverage is incomplete')
    for item in cases:
        shader=PurePosixPath(item.get('shader',''))
        require(safe_component(item.get('shader')) and len(shader.parts)==1 and shader.suffix=='.comp','Corpus source escapes the shared shader inventory')
    require(corpus.get('future_native_protocol',{}).get('historical_failed_llm_quality_gates_overridden') is False,
            'Historical quality failure must remain visible')
    return dict(cases=len(cases),kinds=sorted(KINDS),application_specific_selection=False)


def validate_driver_selection(manifest):
    allowed={'source_revision','profile','selectors','persistent_cache_enabled'}
    require(set(manifest)<=allowed,'Client/model-specific or unknown driver selection field')
    require(re.fullmatch('[0-9a-f]{40}',manifest.get('source_revision','')) is not None,'Exact driver revision required')
    require(isinstance(manifest.get('profile'),str) and manifest['profile'],'Profile identity required')
    require(set(manifest.get('selectors',[]))<={'hardware','capabilities','compiler','precision','shape'},'Model-specific selection is not admitted')
    require(manifest.get('persistent_cache_enabled') is False,'Persistent cache remains disabled')
    return dict(shared_driver=True,application_modified=False)
