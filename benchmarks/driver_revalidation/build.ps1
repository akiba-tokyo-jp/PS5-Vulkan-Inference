# SPDX-License-Identifier: GPL-3.0-or-later
param(
    [Parameter(Mandatory)][string]$WorkspaceRoot,
    [Parameter(Mandatory)][string]$OutDir,
    [Parameter(Mandatory)][string]$BuildId,
    [Parameter(Mandatory)][string]$RadvArchive,
    [string]$RadvProfileManifest,
    [ValidateSet('control','candidate')][string]$Arm='candidate',
    [ValidateSet('tail','lifetime','cache','precision')][string]$Mode='tail',
    [ValidatePattern('^[a-z0-9-]{1,40}$')][string]$CacheNamespace='cumulative-20261021-v1',
    [string]$FloatModules
)
$ErrorActionPreference='Stop'
if (Test-Path -LiteralPath $OutDir) { throw 'Preserve existing output' }
if (!$RadvProfileManifest) { $RadvProfileManifest=Join-Path (Split-Path $RadvArchive -Parent) 'manifest.private.json' }
if (!(Test-Path -LiteralPath $RadvProfileManifest)) { throw 'A matching driver profile manifest with capture_isa=true is required' }
$profile=Get-Content -LiteralPath $RadvProfileManifest -Raw | ConvertFrom-Json
if ($profile.capture_isa -ne $true) { throw 'This hardware fixture requires the diagnostic ISA query; build the profile with --capture-isa' }
if ((Get-FileHash -LiteralPath $RadvArchive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $profile.archive_sha256) { throw 'Driver profile manifest does not match the archive' }
$root=Split-Path $PSScriptRoot -Parent
$source=Join-Path $OutDir 'source/benchmarks/hardware_optimization'
New-Item -ItemType Directory -Path $source -Force | Out-Null
Copy-Item -LiteralPath "$root/vulkan_qualification" -Destination "$OutDir/source/benchmarks/vulkan_qualification" -Recurse
Copy-Item "$root/hardware_optimization/*" $source
Copy-Item "$root/vulkan_qualification/*.comp" $source
$utf8=[Text.UTF8Encoding]::new($false)
$main=Join-Path $source 'main.c'
[IO.File]::WriteAllText($main,"#define BENCH_HARDWARE_BATCH 256`n"+[IO.File]::ReadAllText($main),$utf8)
if ($Mode -eq 'tail') {
    $path=Join-Path $OutDir 'source/benchmarks/vulkan_qualification/main.c'
    $text=[IO.File]::ReadAllText($path)
    if ([regex]::Matches($text,'SAMPLES = 31').Count -ne 1) { throw 'Unexpected dispatch repetition source' }
    [IO.File]::WriteAllText($path,$text.Replace('SAMPLES = 31','SAMPLES = 101'),$utf8)
    $path=Join-Path $OutDir 'source/benchmarks/vulkan_qualification/qualification.inc'
    $text=[IO.File]::ReadAllText($path)
    if ([regex]::Matches($text,'round<7').Count -ne 2) { throw 'Unexpected copy/GEMM repetition source' }
    [IO.File]::WriteAllText($path,$text.Replace('round<7','round<103'),$utf8)
} elseif ($Mode -eq 'lifetime') {
    $common=Join-Path $OutDir 'source/benchmarks/vulkan_qualification/main.c'
    $commonText=[IO.File]::ReadAllText($common)
    $commonText=$commonText.Replace('static FILE *log_file;','static bool revalidation_quiet;'+"`n"+'static FILE *log_file;')
    $commonText=$commonText.Replace('static void report(const char *fmt, ...) {','static void report(const char *fmt, ...) {'+"`n"+'    if(revalidation_quiet && (fmt[0]==''H'' || !strncmp(fmt,"PASS ",5))) return;')
    [IO.File]::WriteAllText($common,$commonText,$utf8)
    $path=Join-Path $source 'hardware.inc'
    $text=[IO.File]::ReadAllText($path)
    $marker='static void run_qualification(VkPhysicalDevice physical,VkDevice device,VkQueue queue,VkQueue queue2,'
    $position=$text.LastIndexOf($marker)
    if ($position -lt 0) { throw 'Missing hardware entry point' }
    $replacement=[IO.File]::ReadAllText("$PSScriptRoot/lifetime.inc")
    [IO.File]::WriteAllText($path,$text.Substring(0,$position)+$replacement,$utf8)
} elseif ($Mode -eq 'cache') {
    [IO.File]::WriteAllText($main,[IO.File]::ReadAllText($main).Replace('#define BENCH_DISABLE_SHADER_CACHE 1',''),$utf8)
    $common=Join-Path $OutDir 'source/benchmarks/vulkan_qualification/main.c'
    $commonText=[IO.File]::ReadAllText($common)
    $environment='    if(setenv("MESA_SHADER_CACHE_DISABLE","false",1) || setenv("MESA_SHADER_CACHE_DIR","/download0/reval-disk-'+$CacheNamespace+'",1) || setenv("MESA_SHADER_CACHE_SHOW_STATS","true",1)) { failures++; return; }'
    $commonText=$commonText.Replace('static void run_probe(void) {','static void run_probe(void) {'+"`n"+$environment)
    [IO.File]::WriteAllText($common,$commonText,$utf8)
    $path=Join-Path $source 'hardware.inc'
    $text=[IO.File]::ReadAllText($path)
    $marker='static void run_qualification(VkPhysicalDevice physical,VkDevice device,VkQueue queue,VkQueue queue2,'
    $position=$text.LastIndexOf($marker)
    if ($position -lt 0) { throw 'Missing cache fixture entry point' }
    $replacement=[IO.File]::ReadAllText("$PSScriptRoot/cache.inc").Replace('REVALIDATION_CACHE_NAMESPACE',$CacheNamespace)
    $prefix=$text.Substring(0,$position).Replace('vkCreateComputePipelines(device,VK_NULL_HANDLE,','revalidation_create_pipelines(device,revalidation_pipeline_cache,')
    $prefix=$prefix.Replace('VK_EXT_SUBGROUP_SIZE_CONTROL_EXTENSION_NAME};','VK_EXT_SUBGROUP_SIZE_CONTROL_EXTENSION_NAME,VK_EXT_PIPELINE_CREATION_FEEDBACK_EXTENSION_NAME};').Replace('create->enabledExtensionCount=2;','create->enabledExtensionCount=3;')
    $text=[IO.File]::ReadAllText("$PSScriptRoot/cache_feedback.inc")+"`n"+$prefix+$replacement
    [IO.File]::WriteAllText($path,$text,$utf8)
} else {
    if (!$FloatModules) { throw 'Explicit validated float modules required' }
    Copy-Item -LiteralPath "$FloatModules/float_controls_spv.h" -Destination $source
    Copy-Item -LiteralPath "$FloatModules/manifest.json" -Destination "$source/float-controls-manifest.json"
    $path=Join-Path $source 'hardware.inc'
    $text=[IO.File]::ReadAllText($path)
    $marker='static void run_qualification(VkPhysicalDevice physical,VkDevice device,VkQueue queue,VkQueue queue2,'
    $position=$text.LastIndexOf($marker)
    if ($position -lt 0) { throw 'Missing precision fixture entry point' }
    $text='static VkPhysicalDeviceFloatControlsProperties revalidation_float;'+"`n"+$text.Substring(0,$position).Replace('get_properties(physical,&properties);','get_properties(physical,&properties); revalidation_float=floats;').Replace('default_execution_modes=1','explicit_execution_mode_fixture=1')+[IO.File]::ReadAllText("$PSScriptRoot/precision.inc")
    [IO.File]::WriteAllText($path,$text,$utf8)
}
$recipe=Join-Path $OutDir 'recipe'
New-Item -ItemType Directory -Path $recipe | Out-Null
foreach ($name in @('build.ps1','lifetime.inc','cache.inc','cache_feedback.inc','precision.inc','generate_float_controls.py')) { Copy-Item -LiteralPath "$PSScriptRoot/$name" -Destination $recipe }
Copy-Item -LiteralPath $RadvProfileManifest -Destination "$recipe/radv-profile-manifest.private.json"
$provenance=@("$recipe/build.ps1","$recipe/lifetime.inc","$recipe/cache.inc","$recipe/cache_feedback.inc","$recipe/precision.inc","$recipe/generate_float_controls.py","$OutDir/source/benchmarks/vulkan_qualification/main.c","$OutDir/source/benchmarks/vulkan_qualification/qualification.inc")
$provenance+="$recipe/radv-profile-manifest.private.json"
if ($Mode -eq 'precision') { $provenance+="$source/float-controls-manifest.json" }
& "$root/vulkan_minimal/build.ps1" -WorkspaceRoot $WorkspaceRoot -OutDir "$OutDir/native" -BuildId $BuildId -LogPath "/download0/qualification-$Arm-log" -GoPath "/download0/qualification-$Arm-permit" -RadvArchive $RadvArchive -SourceDirectory $source -ExtraProvenanceFiles $provenance
if ($LASTEXITCODE -ne 0) { throw 'Manual revalidation fixture build failed' }
