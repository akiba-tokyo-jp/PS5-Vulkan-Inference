# SPDX-License-Identifier: MIT
"""Validate a client relink declaration without enabling persistent caches."""
from build_checks import require


def validate_client_policy(value):
    require(value.get('schema') == 'ps5-client-cache-policy-v1', 'Missing client cache policy')
    require(value.get('disk_shader_cache') is False and
            value.get('serialized_pipeline_cache_read') is False and
            value.get('serialized_pipeline_cache_write') is False,
            'Persistent shader and pipeline caches remain disabled')
    require(value.get('memory_pipeline_reuse') is True, 'Keep live pipeline reuse available')
    require(value.get('qualification') == 'offline-only-native-pending',
            'Do not promote source identity checks to native cache acceptance')
    return True
