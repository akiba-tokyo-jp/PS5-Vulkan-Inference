# SPDX-License-Identifier: GPL-3.0-or-later
# Windows port of PS5_Vulkan's GPL native RADV title link/packaging recipe.
# Adapted from tools/radv-link.sh, Copyright (C) 2026 Mihawk-99.
# Local build only: no transfer, registration, application launch or system write.
param(
    [Parameter(Mandatory)][string]$WorkspaceRoot,
    [Parameter(Mandatory)][string]$OutDir,
    [Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9-]{1,48}$')][string]$BuildId,
    [Parameter(Mandatory)][ValidatePattern('^/(data/ai|download0)/[A-Za-z0-9/_.-]+$')][string]$LogPath,
    [Parameter(Mandatory)][ValidatePattern('^/(data/ai|download0)/[A-Za-z0-9/_.-]+$')][string]$GoPath,
    [ValidatePattern('^PPSA[0-9]{5}$')][string]$TitleId = 'PPSA99190',
    [string]$SdkRoot,
    [string]$Clang,
    [string]$RadvArchive,
    [string]$VulkanHeaders,
    [string]$Glslang,
    [string]$NativeTool,
    [string]$CleanroomLibc,
    [string]$HostDllRoot,
    [string]$SourceDirectory = "$PSScriptRoot",
    [string[]]$ExtraIncludeDirectories = @(),
    [string[]]$ExtraArchives = @(),
    [string[]]$LinkDefinitions = @(),
    [string[]]$ExtraLocalSymbols = @(),
    [hashtable]$ExtraLicenses = @{},
    [string[]]$ExtraProvenanceFiles = @(),
    [switch]$CompileOnly
)
$ErrorActionPreference = 'Stop'
$workspace = (Resolve-Path $WorkspaceRoot).Path
$probeSource = (Resolve-Path $SourceDirectory).Path
if (!$SdkRoot) { $SdkRoot = "$workspace/toolchain/ps5-sdk-radv/ps5-payload-sdk" }
if (!$Clang) { $Clang = "$workspace/toolchain/llvm-mingw-20261006-ucrt-x86_64/bin/clang.exe" }
if (!$RadvArchive) { $RadvArchive = "$workspace/build/gpu_probe/radv-release/lib/libvulkan_radeon.ps5.a" }
if (!$VulkanHeaders) { $VulkanHeaders = "$workspace/toolchain/Vulkan-Headers/include" }
if (!$Glslang) { $Glslang = "$workspace/toolchain/glslang-16.6.0/bin/glslang.exe" }
if (!$NativeTool) { $NativeTool = "$workspace/build/native-host/ps5-native-tool.exe" }
if (!$CleanroomLibc) { $CleanroomLibc = "$workspace/build/native-host/libc-a.prx" }
$sdk = (Resolve-Path $SdkRoot).Path
$compiler = (Resolve-Path $Clang).Path
$headers = (Resolve-Path $VulkanHeaders).Path
$shaderCompiler = (Resolve-Path $Glslang).Path
$vk = (Resolve-Path "$PSScriptRoot/../..").Path
$native = Join-Path $vk 'tooling/native'
$out = [IO.Path]::GetFullPath($OutDir)
if (Test-Path -LiteralPath $out) { throw 'Output directory already exists; preserve previous artifacts' }
if ($LogPath.Contains('..') -or $GoPath.Contains('..') -or $LogPath -eq $GoPath) { throw 'Invalid independent log/permit paths' }
$toolBin = Split-Path $compiler -Parent
# This child build process needs the existing host packager's C++/zlib DLLs.
# No machine/user PATH setting is changed.
if (!$HostDllRoot) {
    $hostDllDirectory = "$workspace/toolchain/msys-clang64/clang64/bin"
} else {
    $hostDllDirectory = (Resolve-Path -LiteralPath $HostDllRoot).Path
}
$env:PATH = "$hostDllDirectory;$toolBin;$env:PATH"
$linker = Join-Path $toolBin 'ld.lld.exe'
$nm = Join-Path $toolBin 'llvm-nm.exe'
New-Item -ItemType Directory -Path "$out/obj","$out/gen","$out/stubs" -Force | Out-Null
[IO.File]::WriteAllText("$out/gen/bench_config.h", "#define BENCH_BUILD_ID `"$BuildId`"`n#define BENCH_LOG_PATH `"$LogPath`"`n#define BENCH_GO_PATH `"$GoPath`"`n", [Text.UTF8Encoding]::new($false))
function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Tool failed with exit ${LASTEXITCODE}: $Program" }
}
$base = @('--no-default-config','-target','x86_64-sie-ps5','-fvisibility-nodllstorageclass=default',
    '-isysroot',$sdk,'-isystem',"$sdk/target/include/c++/v1",'-isystem',"$sdk/target/include",
    '-fno-stack-protector','-fno-plt','-femulated-tls','-fdenormal-fp-math=ieee','-O2','-ffunction-sections','-fdata-sections')
$effectiveTriple = (& $compiler '--no-default-config' '-target' 'x86_64-sie-ps5' '-print-target-triple' | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $effectiveTriple -ne 'x86_64-sie-ps5') { throw "Unexpected native target triple: $effectiveTriple" }
[IO.File]::WriteAllText("$out/gen/target-macros-input.c", "/* Target-only preprocessor proof. */`n", [Text.UTF8Encoding]::new($false))
$macros = (& $compiler @base '-dM' '-E' '-x' 'c' "$out/gen/target-macros-input.c" | Out-String)
if ($LASTEXITCODE -ne 0) { throw 'Native target preprocessor probe failed' }
$explicitProspero = $macros -notmatch '(?m)^#define __PROSPERO__\s+'
if ($explicitProspero) {
    # Only this explicitly verified PS5 target can receive the platform define.
    $base += '-D__PROSPERO__=1'
    $macros = (& $compiler @base '-dM' '-E' '-x' 'c' "$out/gen/target-macros-input.c" | Out-String)
    if ($LASTEXITCODE -ne 0 -or $macros -notmatch '(?m)^#define __PROSPERO__\s+') { throw 'PS5 platform define proof failed' }
}
[IO.File]::WriteAllText("$out/gen/target-macros.txt", $macros, [Text.UTF8Encoding]::new($false))
Write-Output "Verified target=$effectiveTriple __PROSPERO__=defined explicit_define_added=$explicitProspero"
foreach ($shaderInput in Get-ChildItem -LiteralPath $probeSource -Filter '*.comp' | Sort-Object Name) {
    $shaderName = $shaderInput.BaseName + '_spv'
    Invoke-Checked $shaderCompiler @('-V','--target-env','vulkan1.1','--vn',$shaderName,$shaderInput.FullName,'-o',"$out/gen/$shaderName.h")
}
$extraIncludes = @()
foreach ($path in $ExtraIncludeDirectories) { $extraIncludes += @('-I',(Resolve-Path $path).Path) }
Invoke-Checked $compiler ($base + @('-std=c11','-Wall','-Wextra','-Werror','-I',$headers,'-I',"$out/gen") + $extraIncludes + @('-c',"$probeSource/main.c",'-o',"$out/obj/gpu_probe.o"))
Invoke-Checked $compiler ($base + @('-std=c11','-Wall','-Wextra','-Werror','-c',"$PSScriptRoot/native_compat.c",'-o',"$out/obj/native_compat.o"))
foreach ($name in @('app_crt','app_cpp_runtime')) {
    Invoke-Checked $compiler ($base + @('-std=c++20','-Wall','-Wextra','-fno-exceptions','-fno-rtti','-c',"$native/$name.cpp",'-o',"$out/obj/$name.o"))
}
$stubs = @{
    libSceAgc = 'vendor/ps5/sdk/stubs/agc_canary_link_stub.c'
    libSceAgcDriver = 'vendor/ps5/sdk/stubs/agc_driver_canary_link_stub.c'
}
foreach ($library in @('libSceAgc','libSceAgcDriver')) {
    Invoke-Checked $compiler ($base + @('-std=c11','-fPIC','-c',"$vk/$($stubs[$library])",'-o',"$out/obj/${library}_stub.o"))
    Invoke-Checked $linker @('-m','elf_x86_64','--shared','--eh-frame-hdr','-z','max-page-size=0x4000','-mllvm','-emulated-tls','--hash-style=gnu','-soname',"$library.prx",'-o',"$out/stubs/$library.so","$out/obj/${library}_stub.o")
}
if ($CompileOnly) {
    Write-Output "Compiled native title CRT, probe and AGC link stubs in $out; RADV link, packaging and hardware execution remain pending."
    exit 0
}
$archive = (Resolve-Path $RadvArchive).Path
$packager = (Resolve-Path $NativeTool).Path
$libc = (Resolve-Path $CleanroomLibc).Path
$expectedCleanroomSha = 'e6ff45d16adf687855cc3b33b0c8a4132b6504360b221e0a34c7e99fb3ba0036'
if ((Get-FileHash -LiteralPath $libc -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedCleanroomSha) {
    throw 'Clean-room libc differs from the reviewed native-host build; refusing packaging'
}
$resource = (& $compiler '--no-default-config' '--print-resource-dir' | Out-String).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Compiler resource path query failed' }
$builtins = Join-Path $resource 'lib/linux/libclang_rt.builtins-x86_64.a'
$platform = Join-Path $sdk 'target/lib/libps5platform.a'
$runtimes = @("$sdk/target/lib/libc++.a","$sdk/target/lib/libc++abi.a","$sdk/target/lib/libunwind.a",$builtins,$platform)
foreach ($path in $runtimes) { if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing native ELF runtime input: $path" } }
$symbols = (& $nm '--defined-only' $platform 2>&1 | Out-String)
if ($LASTEXITCODE -ne 0) { throw 'Platform symbol inventory failed' }
$flags = @('--wrap=pthread_create','--wrap=pthread_join','--wrap=pthread_detach','--wrap=fclose','--wrap=fflush')
foreach ($definition in $LinkDefinitions) {
    if ($definition -notmatch '^[A-Za-z_][A-Za-z_0-9]*=[A-Za-z_][A-Za-z_0-9]*$') { throw 'Invalid explicit link definition' }
    $flags += "--defsym=$definition"
}
$extraLibraries = @($ExtraArchives | ForEach-Object { (Resolve-Path $_).Path })
foreach ($name in 'malloc calloc realloc free posix_memalign aligned_alloc memalign malloc_usable_size reallocf reallocarray getline getdelim'.Split(' ')) { $flags += "--wrap=$name" }
$aliases = 'qsort_r mkstemps openlog popen pclose open_memstream __xuname __assert __memset_chk regcomp regexec regfree regerror localtime_r newlocale freelocale strtod_l strtof_l dladdr utimensat localeconv_l strtoll_l strtoull_l strtold_l snprintf_l sscanf_l asprintf_l strcoll_l strxfrm_l strftime_l wcscoll_l wcsxfrm_l btowc_l wctob_l iswctype_l mbrlen_l mbrtowc_l mbsrtowcs_l mbsnrtowcs_l wcrtomb_l wcsnrtombs_l mbtowc_l ___mb_cur_max_l ___runetype_l ___tolower_l ___toupper_l __runes_for_locale catopen catgets catclose backtrace backtrace_symbols_fd __cxa_thread_atexit_impl arc4random arc4random_buf arc4random_uniform gmtime_r statvfs fstatvfs futimens clock_nanosleep getaddrinfo freeaddrinfo if_nameindex if_freenameindex opendir fdopendir readdir rewinddir dirfd closedir nl_langinfo nl_langinfo_l getpwuid_r posix_fallocate access openat unlinkat fchmodat fstatat mkdirat renameat memfd_create'.Split(' ')
foreach ($name in @('localeconv','strcasestr','mkstemp','readlink','link','symlink')) {
    if ($symbols -match "(?m)\bT\s+ps5_$name\s*$") { $aliases += $name }
}
foreach ($name in $aliases) { $flags += "--defsym=$name=ps5_$name" }
foreach ($symbol in $ExtraLocalSymbols) {
    if ($symbol -notmatch '^[A-Za-z_][A-Za-z_0-9]*$') { throw 'Invalid explicit local symbol' }
}
$localSymbols = $aliases + $ExtraLocalSymbols
$map = "{`n    local:`n" + (($localSymbols | ForEach-Object { "        $_;" }) -join "`n") + "`n};`n"
[IO.File]::WriteAllText("$out/radv-platform-local.map", $map, [Text.UTF8Encoding]::new($false))
$flags += @('--version-script',"$out/radv-platform-local.map")
# Native titles use libkernel; payload-only web/sys and WebKit providers are
# not interchangeable loader dependencies. Bind the ordinary kernel first.
$sharedStubs = @("$sdk/target/lib/libkernel.so", "$sdk/target/lib/libSceLibcInternal.so") +
    @(Get-ChildItem -LiteralPath "$sdk/target/lib" -Filter '*.so' | Where-Object {
        $_.Name -notin @('libkernel.so','libkernel_sys.so','libkernel_web.so','libkernel_stub_weak.so',
            'libSceLibcInternal.so','libScePosixForWebKit.so')
    } | Sort-Object Name | ForEach-Object { $_.FullName })
$linkArgs = @('-m','elf_x86_64','-pie','-T',"$vk/tooling/psbc/ps5-pie-unwind.ld",'-L',$native,'--eh-frame-hdr','-z','max-page-size=0x4000','-mllvm','-emulated-tls','--hash-style=gnu') + $flags +
    @('--version-script',"$native/app-symbols.map",'--exclude-libs=ALL','-e','_start','-o',"$out/llvm-pie.elf",
    "$out/obj/app_crt.o","$out/obj/app_cpp_runtime.o","$out/obj/gpu_probe.o","$out/obj/native_compat.o","$out/stubs/libSceAgc.so","$out/stubs/libSceAgcDriver.so",
    '-L',"$sdk/target/lib",'--whole-archive',$archive,'--no-whole-archive','--start-group') + $extraLibraries + $runtimes + @('--end-group','--as-needed') + $sharedStubs
Invoke-Checked $linker $linkArgs
Invoke-Checked $packager @('link','--in',"$out/llvm-pie.elf",'--out',"$out/eboot.elf",'--stub-dir',"$sdk/target/lib",'--stub',"$out/stubs/libSceAgc.so",'--stub',"$out/stubs/libSceAgcDriver.so",'--module-sdk','0x02000009','--companion-sdk','0x08050001','--file-name','eboot.elf')
$title = Join-Path $out "title/$TitleId"
New-Item -ItemType Directory -Path "$title/sce_sys","$title/sce_module" -Force | Out-Null
Invoke-Checked $packager @('self','--sign','--in',"$out/eboot.elf",'--out',"$title/eboot.bin",'--magic','0x1D3D154F')
$param = [IO.File]::ReadAllText("$vk/sce_sys/param-radv.json") | ConvertFrom-Json
$param.titleId = $TitleId; $param.conceptId = $TitleId.Substring(4); $param.contentId = "UP9000-${TitleId}_00-PS5AIGPUPROBE001"
$param.localizedParameters.'en-US'.titleName = 'PS5 AI GPU Probe'
[IO.File]::WriteAllText("$title/sce_sys/param.json", ($param | ConvertTo-Json -Depth 20) + "`n", [Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText("$title/.ps5-ai-title", "ps5-ai-native-title-v1`n$TitleId`n", [Text.UTF8Encoding]::new($false))
Copy-Item -LiteralPath $libc -Destination "$title/sce_module/libc.prx"
$icon = Join-Path $vk 'sce_sys/icon0.png'
if (Test-Path -LiteralPath $icon -PathType Leaf) {
    $expectedIconSha = 'cf55b4a476ad46fa4bd1ec5f8040b370eb4b99f8c3b8c606dd39d7a3df394517'
    if ((Get-FileHash -LiteralPath $icon -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedIconSha) { throw 'Pinned original icon changed' }
    Copy-Item -LiteralPath $icon -Destination "$title/sce_sys/icon0.png"
}
$licenseOut = Join-Path $title 'licenses'
New-Item -ItemType Directory -Path $licenseOut -Force | Out-Null
Copy-Item -LiteralPath "$vk/LICENSE" -Destination "$licenseOut/PS5_Vulkan-GPL-3.0.txt"
Copy-Item -LiteralPath "$vk/NOTICE.md" -Destination "$licenseOut/PS5_Vulkan-NOTICE.md"
Copy-Item -LiteralPath "$workspace/vendor/PS5_PayloadSDK/LICENSE" -Destination "$licenseOut/PS5_PayloadSDK-GPL-3.0.txt"
Copy-Item -LiteralPath "$workspace/vendor/PS5_PayloadSDK/platform/src/regex/COPYRIGHT.musl" -Destination "$licenseOut/platform-regex-musl-MIT.txt"
Copy-Item -LiteralPath "$workspace/vendor/PS5_Mesa/docs/license.rst" -Destination "$licenseOut/Mesa-license.rst"
$mesaLicenseRoot = Join-Path $workspace 'vendor/PS5_Mesa/licenses'
foreach ($item in Get-ChildItem -LiteralPath $mesaLicenseRoot -File -Recurse) {
    $relative = $item.FullName.Substring($mesaLicenseRoot.Length).TrimStart([char[]]'\/')
    $destination = Join-Path "$licenseOut/Mesa" $relative
    New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
    Copy-Item -LiteralPath $item.FullName -Destination $destination
}
Copy-Item -LiteralPath "$workspace/toolchain/llvm-mingw-20261006-ucrt-x86_64/LICENSE.TXT" -Destination "$licenseOut/LLVM-Apache-2.0-with-exceptions.txt"
$notices = @'
PS5 AI GPU Probe - local native compute test

Probe application and adapted native packaging recipe: GPL-3.0-or-later.
PS5_Vulkan native CRT, runtime shim, host converter and original icon:
  Copyright 2026 BlackBearReloaded / Mihawk-99, GPL-3.0-or-later.
  See PS5_Vulkan-NOTICE.md and PS5_Vulkan-GPL-3.0.txt.
Mesa/RADV, NIR, ACO and SPIR-V components retain their individual source
  copyrights and licenses; common/core code and PS5 winsys additions are MIT.
  See Mesa-license.rst and the copied Mesa license texts.
Pinned public PS5 Payload SDK platform layer: GPL-3.0-or-later;
  imported musl regex keeps its MIT copyright notice.
LLVM compiler builtins, libc++, libc++abi and libunwind:
  Apache-2.0 WITH LLVM-exception. See the full LLVM license text.

Source revisions and exact input/output digests are in the adjacent build
provenance.json. Corresponding source checkouts remain in this workspace's
vendor and native directories. This build includes no Sony runtime code.
'@
[IO.File]::WriteAllText("$licenseOut/NOTICES.txt", $notices + "`n", [Text.UTF8Encoding]::new($false))
foreach ($entry in $ExtraLicenses.GetEnumerator()) {
    if ($entry.Key -notmatch '^[A-Za-z0-9_.-]{1,80}$') { throw 'Invalid extra license filename' }
    Copy-Item -LiteralPath (Resolve-Path $entry.Value).Path -Destination (Join-Path $licenseOut $entry.Key)
}
(& $packager 'self' '--inspect' '--file' "$title/eboot.bin") | Set-Content -Encoding UTF8 "$out/inspect.txt"
if ($LASTEXITCODE -ne 0) { throw 'Final fSELF inspection failed' }
$stageFiles = @(Get-ChildItem -LiteralPath $title -File -Recurse | Sort-Object FullName | ForEach-Object {
    [ordered]@{ path = $_.FullName.Substring($title.Length).TrimStart([char[]]'\/').Replace('\','/'); bytes = $_.Length; sha256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant() }
})
[IO.File]::WriteAllText("$out/stage-manifest.json", ([ordered]@{ title_id = $TitleId; files = $stageFiles } | ConvertTo-Json -Depth 5) + "`n", [Text.UTF8Encoding]::new($false))
$inputs = @($compiler,$shaderCompiler,$packager,$libc,$archive,$platform,$builtins,"$probeSource/main.c","$PSScriptRoot/native_compat.c","$PSScriptRoot/build.ps1","$native/app_crt.cpp","$native/app_cpp_runtime.cpp","$vk/tools/radv-link.sh","$vk/tooling/psbc/ps5-pie-unwind.ld","$native/ps5-pie.ld","$out/gen/bench_config.h","$out/gen/target-macros.txt","$out/eboot.elf","$title/eboot.bin","$title/sce_module/libc.prx","$out/stage-manifest.json") + $extraLibraries + $runtimes[0..2]
$inputs += @(Get-ChildItem -LiteralPath $probeSource -File | Where-Object Extension -in @('.c','.h','.inc','.comp') | ForEach-Object FullName)
$inputs += @(Get-ChildItem -LiteralPath "$out/gen" -Filter '*_spv.h' | ForEach-Object FullName)
$inputs += @($ExtraLicenses.Values | ForEach-Object { (Resolve-Path $_).Path })
$inputs += @($ExtraProvenanceFiles | ForEach-Object { (Resolve-Path $_).Path })
$hashes = @($inputs | Select-Object -Unique | ForEach-Object { [ordered]@{ path = $_; sha256 = (Get-FileHash -LiteralPath $_ -Algorithm SHA256).Hash.ToLowerInvariant() } })
$provenance = [ordered]@{
    ps5_vulkan_revision = (& git -C $vk rev-parse HEAD | Out-String).Trim()
    sdk_revision = ([IO.File]::ReadAllText("$sdk/.ps5-sdk-revision")).Trim()
    effective_target = $effectiveTriple; explicit_prospero_define_added = $explicitProspero
    hashes = $hashes; staged_files = $stageFiles; deployment_performed = $false; hardware_execution_performed = $false
}
[IO.File]::WriteAllText("$out/provenance.json", ($provenance | ConvertTo-Json -Depth 6) + "`n", [Text.UTF8Encoding]::new($false))
Get-FileHash -Algorithm SHA256 "$title/eboot.bin","$title/sce_module/libc.prx"
Write-Output "Built local native title $title; no transfer, registration or execution performed."
