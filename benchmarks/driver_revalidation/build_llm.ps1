# SPDX-License-Identifier: GPL-3.0-or-later
param(
    [Parameter(Mandatory)][string]$WorkspaceRoot,
    [Parameter(Mandatory)][string]$Python,
    [Parameter(Mandatory)][string]$LlamaSource,
    [Parameter(Mandatory)][string]$LlamaBuild,
    [Parameter(Mandatory)][string]$OutDir,
    [Parameter(Mandatory)][string]$RadvArchive,
    [Parameter(Mandatory)][string]$BuildId,
    [Parameter(Mandatory)][string]$ModelPath,
    [Parameter(Mandatory)][uint64]$ModelBytes,
    [Parameter(Mandatory)][string]$ModelSha256,
    [ValidateSet('control','candidate')][string]$Arm='candidate',
    [uint32]$Prefill=64,[uint32]$Decode=32,[uint32]$Context=128
)
$ErrorActionPreference='Stop'
$source=(Resolve-Path $LlamaSource).Path
$libraries=(Resolve-Path $LlamaBuild).Path
if ((& git -C $source rev-parse HEAD).Trim() -ne '04f7226a2c12c7f382c545a6db5a034266aa53cb') { throw 'Unexpected llama.cpp revision' }
if ((& git -C $source status --porcelain --untracked-files=no | Out-String).Trim()) { throw 'Modified llama.cpp source' }
$fixture=Join-Path $OutDir 'source'
& $Python -B "$PSScriptRoot/prepare_llm.py" --out $fixture --model-path $ModelPath --model-bytes $ModelBytes --model-sha256 $ModelSha256 --prefill $Prefill --decode $Decode --context $Context
if ($LASTEXITCODE -ne 0) { throw 'LLM fixture preparation failed' }
$recipe=Join-Path $OutDir 'recipe'
New-Item -ItemType Directory -Path $recipe | Out-Null
foreach ($name in @('build_llm.ps1','prepare_llm.py')) { Copy-Item -LiteralPath "$PSScriptRoot/$name" -Destination $recipe }
$archives=@("$libraries/src/libllama.a","$libraries/ggml/src/libggml.a","$libraries/ggml/src/ggml-vulkan/libggml-vulkan.a","$libraries/ggml/src/libggml-cpu.a","$libraries/ggml/src/libggml-base.a")
& "$PSScriptRoot/../vulkan_minimal/build.ps1" -WorkspaceRoot $WorkspaceRoot -OutDir "$OutDir/native" -BuildId $BuildId -LogPath "/download0/qualification-$Arm-log" -GoPath "/download0/qualification-$Arm-permit" -RadvArchive $RadvArchive -SourceDirectory $fixture -ExtraIncludeDirectories @("$source/include","$source/ggml/include") -ExtraArchives $archives -ExtraLocalSymbols @('abort','exit','_Exit') -ExtraLicenses @{'llama.cpp-MIT.txt'="$source/LICENSE"} -ExtraProvenanceFiles @("$recipe/build_llm.ps1","$recipe/prepare_llm.py","$source/include/llama.h","$source/ggml/include/ggml.h","$source/ggml/include/ggml-backend.h","$source/ggml/include/ggml-vulkan.h") -LinkDefinitions @('vkGetInstanceProcAddr=vk_icdGetInstanceProcAddr','vkCmdCopyBuffer=vk_common_CmdCopyBuffer','vkGetDeviceProcAddr=vk_common_GetDeviceProcAddr','vkGetPhysicalDeviceFeatures2=vk_common_GetPhysicalDeviceFeatures2')
if ($LASTEXITCODE -ne 0) { throw 'LLM fixture link failed' }
