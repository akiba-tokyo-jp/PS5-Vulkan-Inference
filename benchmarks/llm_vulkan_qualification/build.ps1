# SPDX-License-Identifier: GPL-3.0-or-later
# Manual native title link only. Supply previously cross-built pinned libraries.
param(
    [Parameter(Mandatory)][string]$WorkspaceRoot,
    [Parameter(Mandatory)][string]$LlamaSource,
    [Parameter(Mandatory)][string]$LlamaBuild,
    [Parameter(Mandatory)][string]$OutDir,
    [Parameter(Mandatory)][string]$RadvArchive,
    [Parameter(Mandatory)][string]$BuildId,
    [Parameter(Mandatory)][string]$LogPrefix,
    [Parameter(Mandatory)][string]$PermitPrefix
)
$ErrorActionPreference='Stop'
$source=(Resolve-Path $LlamaSource).Path
$libraries=(Resolve-Path $LlamaBuild).Path
$revision=(& git -C $source rev-parse HEAD | Out-String).Trim()
if($LASTEXITCODE -ne 0 -or $revision -ne '04f7226a2c12c7f382c545a6db5a034266aa53cb') { throw 'Unexpected llama.cpp source revision' }
$dirty=(& git -C $source status --porcelain --untracked-files=no | Out-String).Trim()
if($LASTEXITCODE -ne 0 -or $dirty) { throw 'Modified llama.cpp sources require a separately reviewed fixture' }
$archives=@("$libraries/src/libllama.a","$libraries/ggml/src/libggml.a",
    "$libraries/ggml/src/ggml-vulkan/libggml-vulkan.a","$libraries/ggml/src/libggml-cpu.a",
    "$libraries/ggml/src/libggml-base.a")
$licenses=@{'llama.cpp-MIT.txt'="$source/LICENSE"}
if(Test-Path -LiteralPath "$source/ggml/LICENSE") { $licenses['ggml-MIT.txt']="$source/ggml/LICENSE" }
& "$PSScriptRoot/../vulkan_minimal/build.ps1" -WorkspaceRoot $WorkspaceRoot -OutDir $OutDir `
    -BuildId $BuildId -LogPath $LogPrefix -GoPath $PermitPrefix -RadvArchive $RadvArchive `
    -SourceDirectory $PSScriptRoot -ExtraIncludeDirectories @("$source/include","$source/ggml/include") `
    -ExtraArchives $archives -ExtraLocalSymbols @('abort','exit','_Exit') `
    -ExtraLicenses $licenses -ExtraProvenanceFiles @("$PSScriptRoot/build.ps1","$source/include/llama.h","$source/ggml/include/ggml.h","$source/ggml/include/ggml-backend.h","$source/ggml/include/ggml-vulkan.h") `
    -LinkDefinitions @('vkGetInstanceProcAddr=vk_icdGetInstanceProcAddr',
        'vkCmdCopyBuffer=vk_common_CmdCopyBuffer','vkGetDeviceProcAddr=vk_common_GetDeviceProcAddr',
        'vkGetPhysicalDeviceFeatures2=vk_common_GetPhysicalDeviceFeatures2')
if($LASTEXITCODE -ne 0) { throw 'LLM native title build failed' }
Write-Output 'LLM title linked locally; no model transfer, console launch or CI performed.'
