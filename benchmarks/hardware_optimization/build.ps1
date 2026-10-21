# SPDX-License-Identifier: GPL-3.0-or-later
param(
    [Parameter(Mandatory)][string]$WorkspaceRoot,
    [Parameter(Mandatory)][string]$OutDir,
    [Parameter(Mandatory)][string]$BuildId,
    [Parameter(Mandatory)][string]$RadvArchive,
    [ValidateSet('control','candidate')][string]$Arm='control',
    [ValidateSet(16,64,256)][int]$DispatchBatch=16
)
$ErrorActionPreference='Stop'
$source=Join-Path $OutDir 'source/benchmarks/hardware_optimization'
if (Test-Path -LiteralPath $OutDir) { throw 'Preserve existing build output' }
New-Item -ItemType Directory -Path $source -Force | Out-Null
# Only source and build artifacts are created; this command has no console access.
Copy-Item -LiteralPath "$PSScriptRoot/../vulkan_qualification" -Destination "$OutDir/source/benchmarks/vulkan_qualification" -Recurse
Copy-Item "$PSScriptRoot/*" $source
Copy-Item "$PSScriptRoot/../vulkan_qualification/*.comp" $source
if ($DispatchBatch -ne 16) {
    $main=Join-Path $source 'main.c'
    [IO.File]::WriteAllText($main,"#define BENCH_HARDWARE_BATCH $DispatchBatch`n"+[IO.File]::ReadAllText($main),[Text.UTF8Encoding]::new($false))
}
& "$PSScriptRoot/../vulkan_minimal/build.ps1" -WorkspaceRoot $WorkspaceRoot -OutDir "$OutDir/native" -BuildId $BuildId -LogPath "/download0/qualification-$Arm-log" -GoPath "/download0/qualification-$Arm-permit" -RadvArchive $RadvArchive -SourceDirectory $source -ExtraProvenanceFiles @("$source/../vulkan_qualification/main.c","$source/../vulkan_qualification/qualification.inc","$PSScriptRoot/build.ps1")
if ($LASTEXITCODE -ne 0) { throw 'Hardware fixture build failed' }
