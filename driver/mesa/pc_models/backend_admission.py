# SPDX-License-Identifier: MIT
"""Public-interface admission checks; this module implements no GPU backend."""
from pc_models.queue_contract import AdmissionError


REQUIRED=('shader_abi','descriptor_abi','dispatch_abi','completion_abi',
          'memory_visibility_abi','fault_ownership_abi','public_source_revision',
          'license_reference','same_kernel_comparison_plan')


def validate_contract(manifest):
    if manifest.get('schema')!='public-compute-contract-v1':
        raise AdmissionError('Unknown public compute contract schema')
    if set(manifest)-set(REQUIRED)-{'schema','public_only','native_execution_authorized'}:
        raise AdmissionError('Unreviewed backend contract field')
    if manifest.get('public_only') is not True:
        raise AdmissionError('A legally usable public implementation is required')
    for field in REQUIRED:
        value=manifest.get(field)
        if not isinstance(value,str) or not value.strip() or value.lower() in ('unknown','unverified','none'):
            raise AdmissionError('Unresolved backend requirement: '+field)
    # A well-formed proposal is not a runtime implementation or qualification.
    return dict(contract_complete=True,native_backend_implemented=False,
                native_execution_allowed=False,hardware_overlap=None,
                comparison_requires_identical_kernel_memory_precision_fences=True)


def current_public_contract():
    # The existing Vulkan winsys platform contract supplies native submission;
    # it does not supply a complete standalone public AGC shader runtime.
    return dict(schema='public-compute-contract-v1',public_only=True,
                **{name:None for name in REQUIRED})
