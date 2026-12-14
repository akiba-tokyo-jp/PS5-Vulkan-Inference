# PS5 Vulkan Inference

**[English](#english) | [日本語](#日本語)**

---

## English

Unofficial downstream derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan) (`f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed`) and [mihawk-99/PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa) (Mesa 26.2.0 `1ba9874f478657ccf6da72ce55f0260164cc0bd0`), providing reusable **PS5 Vulkan / RADV** compiler, submission/completion, compute-barrier, and profile-scoped shader-cache mechanisms for native PS5 LLM inference and image generation.

Native RADV (`libvulkan_radeon.experimental.a`) is statically linked into each PS5 title. This repository does not install a desktop driver, modify PS5 firmware, distribute proprietary SDKs, runtime binaries, or model weights, or claim Sony, AMD, Khronos, Mesa, or upstream endorsement. Read [UPSTREAM.md](UPSTREAM.md), [DOWNSTREAM.md](DOWNSTREAM.md), and the [documentation index](docs/README.md).

```mermaid
flowchart TD
  A["Vulkan Client (llama.cpp / GGML / MOSS)"] --> B[Vulkan API]
  B --> C[Statically Linked PS5 RADV]
  D[SPIR-V Shaders] --> E[Mesa NIR & ACO]
  E --> C
  C --> F["PS5 Winsys (Memory, Submit, Completion)"]
  F --> G[PS5 AGC & Kernel Services]
  G --> H[PS5 Custom AMD GPU & Shared GDDR6]
```

### Current Driver Architecture (`cumulative-compute-gl2-cache-fastwait`)

Shared driver profiles are built explicitly via [`driver/mesa/build_profile.py`](driver/mesa/build_profile.py) against the [driver integration contract](docs/driver_integration_contract.md), replacing only the targeted archive members (`8 / 704` on `cumulative-compute-gl2-cache-fastwait`) while preserving client-native platform and allocator objects (`radv_device.c.o`, `radv_device_memory.c.o`, `radv_physical_device.c.o`) byte-for-byte:

* **Completion-Snapshot Correctness, Sequence-Checked Idle Fast Path & Paced Micro-Sleep Fence Wait** (`winsys_ps5_radv_ps5_winsys.c.o`): rechecks the submitted sequence around marker sampling (`5/24 -> 0/24` false completions in deterministic schedules), short-circuits completed-fence queries when the sampled sequence is already observed idle, paces initial `1.5 ms` spin polling with `32x pause` to curb UMA marker cache-line snoop contention, and replaces the `1,000 us` post-spin sleep cliff with `50 us` micro-sleeps on multi-millisecond compute/prefill submissions.
* **NIR/ACO Half-Select & Conservative Late LICM Compiler Passes** (`radv_shader.c.o`): folds packed-half selection before F32 widening (`H1`) and hoists conservative loop-invariant addressing (`H3`) while preserving F32 accumulation, subgroup contracts, and SPIR-V floating-point controls.
* **Lightweight `BOTTOM_OF_PIPE_TS` Completion `GCR` & Mid-Chain `GL2` Retention** (`winsys_ps5_radv_ps5_cs.c.o`, `radv_queue.c.o`): retires unobserved submissions (`signal_count == 0`) with `GCR=0x000` and host-signaled submissions with `GCR=0x200` (`GL2_WB` without `GL2_INV`), omits redundant non-waiting `INV_ICACHE`, and retains shared 4 MiB `GL2` across consecutive unobserved mid-chain preambles (`INV_SCACHE | INV_VCACHE`).
* **Non-Graphics Compute Queue CB/DB/EOP Elision & Barrier `GL2` Retention** (`radv_cmd_buffer.c.o`, `meta_radv_meta_buffer.c.o`): on non-graphics compute/transfer queues (`queue_family_index != 0` mapped onto `RADV_QUEUE_GENERAL`), omits unreachable 16-RB CB/DB metadata flushes, `PS_PARTIAL_FLUSH`, and `CACHE_FLUSH_AND_INV_TS_EVENT` DRAM EOP polling stalls, and retains shared `GL2` across GPU-internal buffer barriers while honoring `HOST_WRITE` (`INV_L2`), `HOST_READ` (`WB_L2`), and non-MEC `<4 KiB` `PKT3_WRITE_DATA` (`MEM_GRBM`).
* **Blake3 Profile-Scoped Persistent Shader & Pipeline Cache** (`disk_cache.c.o`, `vk_pipeline_cache.c.o`): keeps persistent caches **disabled by default**, and when a qualified client explicitly sets `RADV_PS5_PROFILE_CACHE_ID`, derives a Blake3-isolated `disk_cache` `driver_id` and `VkPipelineCache` header UUID with lock-free atomic hit/miss/put telemetry (`radv_ps5_disk_cache_get_stats()`).

Single-factor and intermediate profiles (`control`, `mixed-fma`, `late-licm`, `combined`, `cumulative-idle`, `cumulative-gl2-mid-split`, `cumulative-compute-gl2`, `cumulative-compute-gl2-cache`) remain selectable in [`driver/mesa/build_profile.py`](driver/mesa/build_profile.py) for rollback and isolated A/B verification. Step-by-step progression, statistical cohorts, and excluded trials live in [current status](docs/VULKAN_PROBE_ACTIVE.md), [driver revalidation](docs/experiments/current-driver-revalidation.md), and the [experiment guide](docs/experiments/README.md).

### Current Measured Results & Client Status

| Validation scope | Workload / cohort | Current measured result |
| --- | --- | --- |
| Standalone matrix compute (`H1 + H3` compiler profile) | 256x256 FP16->F32, 15 paired 4-profile blocks | **-19.182% (Wave32) / -24.056% (Wave64)** GPU time vs `control`; **24/24** matrix conditions <=5% noninferior; exact numeric & half-encoding readbacks |
| Fence completion & generic Vulkan suite (`cumulative-idle`) | 15 alternating launch pairs + two 30-min submission soaks | Completed-fence hot query **350.306 ns -> 31.585 ns (-90.953%)**; **35/42** generic metrics <=5% noninferior, 7 inconclusive, **0** regressions >5%; **4,674,919+** soak submissions with **0** errors |
| [PS5 Qwen Flash Next](https://github.com/akiba-tokyo-jp/PS5-Qwen-Flash-Next) (isolated driver delta) | `qwen3.8-flash-next`, `n_ctx = 2048`, 17-request HTTP/SSE suite | Compute `GL2`/EOP elision cut suite **-3,229.62 ms** (**+12.0% / +13.0%** exact-prefix decode); Blake3 profile cache hit **157/157 (100%)** on warm restart (**0** cross-profile hits, **-808.4 ms / -16.2%** `R0_cold` TTFT); **17/17** exact greedy parity |
| [PS5 Qwen Flash Next](https://github.com/akiba-tokyo-jp/PS5-Qwen-Flash-Next) (current production pin) | Pinned `cumulative-compute-gl2-cache-fastwait` + persistent `VkDescriptorSet` / spin-kick / 3,968-slot MoE Qwen runtime | **139/139 (100%)** warm shader cache hits (`0` misses), **33.08–36.73 tok/s** Direct-RAM exact-prefix decode, **104,950.2 ms** cold-SSD suite (**-3,771.8 ms / -3.47%**), **27.87 tok/s** 761-tok prefill, **17/17** exact greedy parity |
| Small-LLM regression & MOSS Image compatibility | 6 LLM pairs (15M / 1.1B) & 12 MOSS generations | **46,656,000 / 46,656,000** GPU A/B scalars exact across driver profiles (**5/6 CPU-reference NRMSE cases fail equally on both profiles**, initial `1.159915% > 1%`); MOSS **12/12** images bit-identical (`~44.84 s`, zero warm pool growth) |

> **Qualification boundaries:** Isolated kernel or fence-query gains do not imply universal inference speedup, and selectable source integration does not change default runtime activation. Persistent shader/pipeline caches remain disabled whenever `RADV_PS5_PROFILE_CACHE_ID` is unset. The failed Small-LLM CPU-reference NRMSE gate, interrupted 1,800-second repeated-lifecycle gate, remaining inconclusive generic tail intervals, and full Vulkan CTS remain unqualified.

### Build, Host Checks & License

Offline profile build (requires pinned `PS5_Mesa` `1ba9874f478657ccf6da72ce55f0260164cc0bd0`, pristine reference archive SHA-256 `149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa`, and client compile database; performs zero console/GPU access or CI — see [`driver/mesa/README.md`](driver/mesa/README.md)):

```powershell
python driver/mesa/build_profile.py `
  --mesa-source $mesaSource `
  --compile-commands $nativeCompileDatabase `
  --archive $clientPristineArchive `
  --original-reference $pinnedGenericReference `
  --expected-base-sha256 $clientArchiveSha256 `
  --llvm-ar $llvmAr `
  --profile cumulative-compute-gl2-cache-fastwait `
  --out .local/profile-build
```

Offline host regression tests (Python 3.11+, zero console traffic; **GitHub Actions and all CI including `make ci` are strictly disabled and prohibited**):

```powershell
python -B -m unittest tests/test_driver_profiles.py tests/test_ai_experiment.py tests/test_vulkan_minimal_summary.py -v
python -B -m unittest discover -s tools -p "test_*.py" -v
```

* [`driver/mesa/`](driver/mesa/) — Selectable RADV/NIR/ACO/cache patch series, `build_profile.py`, and host verification scripts
* [`benchmarks/`](benchmarks/vulkan_minimal/README.md) & [`tests/`](tests/) — Minimal Vulkan, hardware-compiler, Small-LLM, and MOSS qualification fixtures plus offline contract tests
* [`docs/`](docs/README.md) — [Integration contract](docs/driver_integration_contract.md), [active status](docs/VULKAN_PROBE_ACTIVE.md), [PS5 GPU hardware study](docs/ps5_gpu_hardware_optimization.md), [getting started](docs/GETTING_STARTED.md), and upstream references

Inherited [GPL-3.0-or-later](LICENSE) terms apply alongside component-specific licenses (Mesa MIT patches, LGPL-2.1-or-later graphics broker, and third-party notices in [NOTICE.md](NOTICE.md) and [UPSTREAM.md](UPSTREAM.md)). See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## 日本語

[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan)（`f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed`）および [mihawk-99/PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa)（Mesa 26.2.0 `1ba9874f478657ccf6da72ce55f0260164cc0bd0`）から派生した非公式ダウンストリームリポジトリであり、PS5ネイティブLLM推論および画像生成向けの再利用可能な **PS5 Vulkan / RADV** コンパイラ・Submit/完了同期・Computeバリア・プロファイル分離型シェーダキャッシュ機構を提供します。

ネイティブRADV（`libvulkan_radeon.experimental.a`）は各PS5タイトルへ静的リンクされます。本リポジトリはPC用ドライバの導入やPS5ファームウェアの改変を行わず、プロプライエタリSDK・実機バイナリ・モデル重み・認証情報も一切配布しません（帰属と責務境界は [UPSTREAM.md](UPSTREAM.md)・[DOWNSTREAM.md](DOWNSTREAM.md)・[ドキュメント索引](docs/README.md) を参照）。

### 現在の最新ドライバ構成（`cumulative-compute-gl2-cache-fastwait`）

共通ドライバプロファイルは [ドライバ統合契約](docs/driver_integration_contract.md) に基づき [`driver/mesa/build_profile.py`](driver/mesa/build_profile.py) で明示的にビルドします。クライアント固有のプラットフォーム／アロケータ部材（`radv_device.c.o`, `radv_device_memory.c.o`, `radv_physical_device.c.o`）をバイト単位で温存したまま、対象アーカイブ部材（`cumulative-compute-gl2-cache-fastwait` では `704` 部材中 `8` 部材）のみを差し替えます：

* **完了スナップショット整合性修正・アイドル完了高速経路＆マイクロ待機フェンス同期**（`winsys_ps5_radv_ps5_winsys.c.o`）：マーカー読み取り前後のSubmit順序再検証により擬似完了（決定的スケジュール検証で `5/24 -> 0/24`）を解消し、確認済みアイドル順序に対する完了済みフェンス問い合わせを高速応答するとともに、初期 `1.5 ms` スピン中の `32x pause` ペーシングでUMAマーカーキャッシュラインのスヌープ競合を抑え、長時間Compute/Prefill Submit完了待ちの `1,000 us` スリープ段差を `50 us` マイクロスリープへ短縮します。
* **NIR/ACO Half選択畳み込み＆保守的後期LICMパス**（`radv_shader.c.o`）：F32アキュムレーション・Subgroup契約・SPIR-V浮動小数点制御を維持したまま、F32拡張前のpacked-half選択畳み込み（`H1`）および保守的ループ不変アドレスホイスト（`H3`）を適用します。
* **軽量 `BOTTOM_OF_PIPE_TS` 完了 `GCR` ＆ 中間Submit間 `GL2` 保持**（`winsys_ps5_radv_ps5_cs.c.o`, `radv_queue.c.o`）：ホスト未監視Submit（`signal_count == 0`）を `GCR=0x000`、シグナル付きSubmitを `GCR=0x200`（`GL2_INV` なしの `GL2_WB`）で完了させ、待機なしプリアンブルの冗長な `INV_ICACHE` を省略するとともに、連続する中間Submitプリアンブル（`INV_SCACHE | INV_VCACHE`）間で共有4 MiB `GL2` を保持します。
* **非グラフィックスComputeキューCB/DB/EOP待機省略＆バリア間 `GL2` 保持**（`radv_cmd_buffer.c.o`, `meta_radv_meta_buffer.c.o`）：非グラフィックスCompute/Transferキュー（`RADV_QUEUE_GENERAL` にマップされる `queue_family_index != 0`）において、到達不能な16-RB CB/DBメタデータフラッシュ・`PS_PARTIAL_FLUSH`・`CACHE_FLUSH_AND_INV_TS_EVENT` DRAMポーリング待機を省略し、`HOST_WRITE`（`INV_L2`）・`HOST_READ`（`WB_L2`）・`<4 KiB` `PKT3_WRITE_DATA`（`MEM_GRBM`）を厳守しつつGPU内部バッファバリア間で共有 `GL2` を維持します。
* **Blake3 プロファイル分離型永続シェーダ／パイプラインキャッシュ**（`disk_cache.c.o`, `vk_pipeline_cache.c.o`）：永続キャッシュを **デフォルト無効** に維持した上で、クライアントが `RADV_PS5_PROFILE_CACHE_ID` を明示指定した場合のみBlake3で分離された `disk_cache` `driver_id` と `VkPipelineCache` ヘッダUUIDを導出し、ロックフリー統計（`radv_ps5_disk_cache_get_stats()`）を公開します。

ロールバックおよび単一因子A/B検証用として中間プロファイル（`control`, `mixed-fma`, `late-licm`, `combined`, `cumulative-idle`, `cumulative-gl2-mid-split`, `cumulative-compute-gl2`, `cumulative-compute-gl2-cache`）も [`driver/mesa/build_profile.py`](driver/mesa/build_profile.py) から選択可能です。段階別の検証経緯・統計区間・不採用試行の詳細は [現在のステータス](docs/VULKAN_PROBE_ACTIVE.md)・[現行ドライバ再検証](docs/experiments/current-driver-revalidation.md)・[実験ガイド](docs/experiments/README.md) を参照してください。

### 現在の実測効果とクライアント検証状況

| 検証対象 | ワークロード / コホート | 現在の実測結果 |
| --- | --- | --- |
| 単体行列演算（`H1 + H3` コンパイラ構成） | 256x256 FP16->F32（15ブロック4プロファイル比較） | `control` 比 **-19.182%（Wave32）/ -24.056%（Wave64）** GPU時間短縮、全 **24/24** 行列条件で <=5% 非劣性、数値・half診断出力完全一致 |
| フェンス完了同期＆汎用Vulkanスイート（`cumulative-idle`） | 交互15ペア起動 ＋ 30分連続Submit耐久×2本 | 完了済みフェンス問い合わせ中央値 **350.306 ns -> 31.585 ns（-90.953%）**、汎用42指標中 **35件** 非劣性・7件不確定・5%超悪化 **0件**、連続耐久 **4,674,919回超** エラー **0件** |
| [PS5 Qwen Flash Next](https://github.com/akiba-tokyo-jp/PS5-Qwen-Flash-Next)（ドライバ単体差分） | `qwen3.8-flash-next`（`n_ctx = 2048`、17リクエストHTTP/SSE） | Compute `GL2`/EOP最適化で総時間 **-3,229.62 ms**（Exact Decode **+12.0% / +13.0%**）、Blake3分離キャッシュでウォーム再起動 **157/157（100%）** ヒット（異プロファイル衝突 **0件**・初回 `R0_cold` TTFT **-808.4 ms / -16.2%**）、**17/17** Greedy完全一致 |
| [PS5 Qwen Flash Next](https://github.com/akiba-tokyo-jp/PS5-Qwen-Flash-Next)（現行本番ピン構成） | `cumulative-compute-gl2-cache-fastwait` ＋ 永続 `VkDescriptorSet` / スピンKick / 3,968スロットMoEランタイム | ウォームシェーダキャッシュ **139/139（100%）** ヒット（ミス `0`）、Direct-RAM Exact-prefix Decode **33.08〜36.73 tok/s**、SSD空17リクエスト総時間 **104,950.2 ms**（**-3,771.8 ms / -3.47%**）、761トークン長文Prefill **27.87 tok/s**、**17/17** 完全一致 |
| 小規模LLM回帰＆MOSS Image互換性 | LLM 6ペア（15M / 1.1B）＆ MOSS画像生成12枚 | プロファイル間GPU出力 **46,656,000 / 46,656,000** 完全一致（**CPU参照NRMSEゲートは6ケース中5ケースで両プロファイル同等に不通過**、初回 `1.159915% > 1%`）、MOSS画像 **12/12枚** ビット完全一致（約 `44.84 s`・メモリプール増大ゼロ） |

> **認定範囲と制約に関する注記：** 単体カーネルやフェンス問い合わせの短縮は全推論ワークロードの高速化を保証するものではなく、選択式ソース統合はデフォルト有効化を意味しません。`RADV_PS5_PROFILE_CACHE_ID` 未指定時の永続シェーダ／パイプラインキャッシュは引き続き無効維持となり、小規模LLMのCPU参照NRMSEゲート、中断された1,800秒反復ライフサイクルゲート、一部汎用テール区間、およびフルVulkan CTSは未認定です。

### ビルド・ホスト検証・ライセンス

オフラインプロファイルビルド（固定 `PS5_Mesa` `1ba9874f478657ccf6da72ce55f0260164cc0bd0`・基準アーカイブ SHA-256 `149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa`・コンパイルDBを入力とし、実機通信やCIは一切行いません。詳細は [`driver/mesa/README.md`](driver/mesa/README.md)）：

```powershell
python driver/mesa/build_profile.py `
  --mesa-source $mesaSource `
  --compile-commands $nativeCompileDatabase `
  --archive $clientPristineArchive `
  --original-reference $pinnedGenericReference `
  --expected-base-sha256 $clientArchiveSha256 `
  --llvm-ar $llvmAr `
  --profile cumulative-compute-gl2-cache-fastwait `
  --out .local/profile-build
```

ホストPC単体で実行可能なオフライン回帰テスト（Python 3.11+、PS5実機通信なし。**GitHub Actionsおよび `make ci` を含むあらゆるCIの実行は厳禁・無効化されています**）：

```powershell
python -B -m unittest tests/test_driver_profiles.py tests/test_ai_experiment.py tests/test_vulkan_minimal_summary.py -v
python -B -m unittest discover -s tools -p "test_*.py" -v
```

* [`driver/mesa/`](driver/mesa/) — 選択式 RADV/NIR/ACO/キャッシュパッチ群、`build_profile.py`、ホスト検証スクリプト
* [`benchmarks/`](benchmarks/vulkan_minimal/README.md)・[`tests/`](tests/) — 最小Vulkan・コンパイラ・小規模LLM・MOSS検証フィクスチャおよびオフライン契約テスト
* [`docs/`](docs/README.md) — [ドライバ統合契約](docs/driver_integration_contract.md)、[現在のステータス](docs/VULKAN_PROBE_ACTIVE.md)、[PS5 GPUハードウェア調査](docs/ps5_gpu_hardware_optimization.md)、[導入手順](docs/GETTING_STARTED.md)、上流継承資料
* **ライセンス**：上流継承の [GPL-3.0-or-later](LICENSE) に加え、各コンポーネントの個別ライセンス（Mesa由来MITパッチ、LGPL-2.1-or-later グラフィックスブローカ等：[NOTICE.md](NOTICE.md)・[UPSTREAM.md](UPSTREAM.md)）が適用されます。コントリビューション規約は [CONTRIBUTING.md](CONTRIBUTING.md) を参照してください。
