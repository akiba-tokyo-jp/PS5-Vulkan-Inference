# PS5 Vulkan Inference

**[English](#english) | [日本語](#日本語)**

---

## English

**An unofficial downstream derivative of [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan), focused on reusable PS5 Vulkan/RADV driver improvements for image generation and LLM inference.**

Upstream PS5 Vulkan drivers, hardware probes, native tooling, and graphics history originate from [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan) (`f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed`) and [mihawk-99/PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa) (Mesa 26.2.0 `1ba9874f478657ccf6da72ce55f0260164cc0bd0`). Read [UPSTREAM.md](UPSTREAM.md) and [DOWNSTREAM.md](DOWNSTREAM.md) for attribution and scope. Native RADV is linked statically into each PS5 title; this private repository does not install a desktop driver, modify PS5 firmware, or claim Sony/AMD/upstream endorsement.

```mermaid
flowchart TD
  A[Vulkan Client: MOSS / llama.cpp / GGML] --> B[Vulkan API]
  B --> C[Statically Linked PS5 RADV]
  D[SPIR-V Shaders] --> E[Mesa NIR & ACO]
  E --> C
  C --> F[PS5 Winsys: Memory, Submit, Completion]
  F --> G[PS5 AGC & Kernel Services]
  G --> H[PS5 Custom AMD GPU & Shared GDDR6]
```

### Integrated Selectable Driver Profiles & Measured Effects

Shared driver profiles are selected explicitly via [`driver/mesa/build_profile.py`](driver/mesa/build_profile.py) against the [driver integration contract](docs/driver_integration_contract.md) (un-scoped persistent shader/pipeline caches remain disabled by default unless a client pins `RADV_PS5_PROFILE_CACHE_ID` on `cumulative-compute-gl2-cache`):

| Profile / Mechanism | Fixed 15-block 256x256 FP16->F32 GPU time (Wave32 / Wave64) | Matrix <=5% noninferiority | Key completion / generic result |
| --- | ---: | ---: | --- |
| `H1` (packed-half select before F32 widening) | **-12.824% / -14.254%** | 23/24 (1 inconclusive) | 1,048,576 half-encoding diagnostic outputs exact |
| `H3` (conservative late LICM addressing) | **-8.002% / -12.743%** | 24/24 | Exact integer, copy, and reference GEMM readbacks |
| `cumulative-idle` (`H1 + H3` + sequence-checked cached idle completion) | **-19.182% / -24.056%** (initial 5-pair: -19.28% / -23.08%) | 24/24 | Completed-fence hot query median **350.306 ns -> 31.585 ns** (**-90.953%**); 33/42 generic metrics noninferior, 9 inconclusive, 0 regressions >5% |
| `cumulative-gl2-mid-split` (`cumulative-idle` + `BOTTOM_OF_PIPE_TS` `GCR=0x000/0x200` + mid-chain preamble `GL2` retention) | Inherits `H1 + H3` compiler profile | Inherits `cumulative-idle` | Live PS5 `qwen3.8-flash-next` 17-request suite **122,706.39 -> 122,247.01 ms** (**-459.38 ms**, **17/17** exact greedy parity; `D1` intermediate `122,367.63 ms`) |
| `cumulative-compute-gl2` (`cumulative-gl2-mid-split` + non-graphics compute queue CB/DB EOP wait elision & barrier `GL2` retention) | Inherits `H1 + H3` compiler profile | Inherits `cumulative-idle` | Live PS5 `qwen3.8-flash-next` 17-request suite **122,706.39 -> 119,476.77 ms** (**-3,229.62 ms** vs `cumulative-idle`, **-2,770.24 ms** vs `D1B`, **17/17** rows faster & **17/17** exact parity; `R2`/`R4` exact decode **24.420 / 24.680 tok/s**, **+12.0% / +13.0%**) |
| `cumulative-compute-gl2-cache` (`cumulative-compute-gl2` + Blake3 `RADV_PS5_PROFILE_CACHE_ID`-isolated `disk_cache` & `VkPipelineCache` UUID) | Inherits `H1 + H3` compiler profile | Inherits `cumulative-idle` | Standalone `D2` qualification: **157/157 (100%)** warm pipeline hits, **0** cross-profile hits, `R0_cold` TTFT **4,989.2 -> 4,180.8 ms (-808.4 ms / -16.2%)**, 17-request suite **122,706.39 -> 121,623.09 ms (-1,083.30 ms)**, **17/17** exact parity |

Detailed statistical cohorts and intervals: [current driver revalidation](docs/experiments/current-driver-revalidation.md), [performance JSON](docs/experiments/current-driver-revalidation-performance.json), [cumulative report](docs/experiments/hardware-cumulative-idle.md), [compiler qualification](docs/experiments/hardware-compiler-qualification.md), and [submit/wait qualification](docs/experiments/submit-wait-qualification.md).

### Downstream Client Validation & Known Limits

* **MOSS Image**: 12/12 generated images bit-identical with zero warm pool growth; whole-image medians (`44.855207 s` control, `44.862632 s` H1, `44.839622 s` H3 vs `44.839066 s` existing) show no practical whole-image speedup.
* **Small-LLM driver delta & CPU-reference gate**: 46,656,000 compared GPU output values (7,392,000 in the initial series) match 100% across driver profiles, and two 30-minute continuous-submission soaks (4,673,547+ submissions) passed with zero errors. However, **5 of 6 expanded LLM CPU-reference cases fail equally on both profiles** (initial NRMSE `1.159915% > 1%` limit).
* **PS5 Qwen Flash Next (`qwen3.8-flash-next`, Title `PPSA99191`, `n_ctx = 2048`, 2026-12-12 .. 2026-12-13)**: validated selectable profiles `cumulative-gl2-mid-split`, `cumulative-compute-gl2`, and `cumulative-compute-gl2-cache` on the live 17-request HTTP/SSE suite (**17/17** exact greedy parity): `D1B` (`cumulative-gl2-mid-split`) reduced suite time `122,706.39 -> 122,247.01 ms` (`-459.38 ms`); `D3B2` (`cumulative-compute-gl2`) cut suite time to **`119,476.77 ms` (`-3,229.62 ms`)** across all 17/17 requests and lifted exact-prefix decode `R2`/`R4` to **`24.420 / 24.680 tok/s`** (`+12.0% / +13.0%`); and `D2` (`RADV_PS5_PROFILE_CACHE_ID`-isolated persistent shader/pipeline cache) achieved **157/157 (100%)** warm restart pipeline hits with **0** cross-profile collisions, cutting `R0_cold` first-request prefill/TTFT `4,989.2 -> 4,180.8 ms` (`-808.4 ms` / `-16.2%`) and standalone suite total `122,706.39 -> 121,623.09 ms` (`-1,083.30 ms`). Neutral/slower trials (`D3A` `122,304.95 ms`, `D3C` `119,668.38 ms`, earlier winsys backoff and NIR/ACO recompute trials) were excluded.
* **Unqualified scopes**: microbenchmark or fence-query gains do not imply universal inference speedup, and selectable source integration does not change default activation. Un-scoped persistent caches remain disabled whenever `RADV_PS5_PROFILE_CACHE_ID` is unset; the interrupted 1,800-second repeated-lifecycle gate, unresolved tail intervals, and full Vulkan CTS remain unqualified.

### Branches, Reproduction & License

* **Branches**: `main` integrates selectable shared-driver profiles, manual qualification tools, and maintained documentation ([active status](docs/VULKAN_PROBE_ACTIVE.md), [validation principles](docs/VULKAN_PROBE_PLAN.md), [hardware study](docs/ps5_gpu_hardware_optimization.md), [docs index](docs/README.md)). Isolated factor/control branches (`fix/ps5-completion-snapshot`, `experiment/ai-submit-wait-qualification`, `experiment/hw-validation`, `experiment/hw-mixed-fma`, `experiment/hw-q4-loads`, `experiment/hw-combined`, `experiment/hw-cumulative-idle`, etc.) are indexed in the [experiment guide](docs/experiments/README.md) and [integration ledger](docs/experiments/hardware-integration-ledger.md).
* **Workflow & CI prohibition**: follow [getting started](docs/GETTING_STARTED.md) with pinned inputs, a single active native GPU owner, and restoration of the original SELF after console tests. **GitHub Actions and all CI (`make ci`) are strictly disabled and prohibited.**
* **License**: inherited GPL-3.0-or-later notices apply alongside component-specific licenses (Mesa MIT patches, LGPL-2.1-or-later broker); see [LICENSE](LICENSE), [NOTICE.md](NOTICE.md), and [UPSTREAM.md](UPSTREAM.md). No proprietary Sony SDK, console runtime binary, credential, model weight, or raw capture is distributed here.

---

## 日本語

**[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan) から派生した非公式ダウンストリームリポジトリであり、画像生成およびLLM推論向けの再利用可能な PS5 Vulkan / RADV ドライバ改善を扱います。**

ベースとなるPS5 Vulkanドライバ・ハードウェアプローブ・ネイティブツール群は上流の [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan)（`f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed`）および [mihawk-99/PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa)（Mesa 26.2.0 `1ba9874f478657ccf6da72ce55f0260164cc0bd0`）に由来します（帰属と責務境界は [UPSTREAM.md](UPSTREAM.md)・[DOWNSTREAM.md](DOWNSTREAM.md) を参照）。RADVは各PS5タイトルへ静的リンクされる構成であり、PC用ドライバの導入やPS5ファームウェアの改変は行いません。

### 統合済み選択式ドライバプロファイルと単体実測効果

共通ドライバプロファイルは [ドライバ統合契約](docs/driver_integration_contract.md) に基づき [`driver/mesa/build_profile.py`](driver/mesa/build_profile.py) で明示的に選択します（`cumulative-compute-gl2-cache` でクライアントが `RADV_PS5_PROFILE_CACHE_ID` を明示指定する場合を除き、永続シェーダ／パイプラインキャッシュはデフォルト無効維持）：

| プロファイル / 機構 | 固定15ブロック 256x256 FP16->F32 GPU時間短縮（Wave32 / Wave64） | 行列 <=5% 非劣性判定 | 完了同期・汎用検証結果 |
| --- | ---: | ---: | --- |
| `H1`（F32拡張前のpacked-half選択畳み込み） | **-12.824% / -14.254%** | 23/24（1件不確定） | 1,048,576個のhalfエンコード診断出力が完全一致 |
| `H3`（保守的後期LICMアドレッシング） | **-8.002% / -12.743%** | 24/24 | 整数・コピー・参照GEMM読み戻しが完全一致 |
| `cumulative-idle`（`H1 + H3` ＋ 順序再確認付きアイドル完了キャッシュ） | **-19.182% / -24.056%**（初回5組：-19.28% / -23.08%） | 24/24 | 完了済みフェンス問い合わせ相当中央値 **350.306 ns -> 31.585 ns**（**-90.953%**）、汎用42指標中33件非劣性・9件不確定・5%超悪化0件 |
| `cumulative-gl2-mid-split`（`cumulative-idle` ＋ `BOTTOM_OF_PIPE_TS` `GCR=0x000/0x200` ＋ 中間Submitプリアンブル `GL2` 保持） | `H1 + H3` コンパイラ構成を継承 | `cumulative-idle` を継承 | PS5実機 `qwen3.8-flash-next` 17リクエスト総時間 **122,706.39 -> 122,247.01 ms**（**-459.38 ms**、**17/17** Greedy完全一致、中間段階 `D1` `122,367.63 ms`） |
| `cumulative-compute-gl2`（`cumulative-gl2-mid-split` ＋ 非グラフィックスComputeキューCB/DB EOP待機省略＆バリア `GL2` 保持） | `H1 + H3` コンパイラ構成を継承 | `cumulative-idle` を継承 | PS5実機 `qwen3.8-flash-next` 17リクエスト総時間 **122,706.39 -> 119,476.77 ms**（`cumulative-idle` 比 **-3,229.62 ms**、`D1B` 比 **-2,770.24 ms**、**17/17** 全リクエスト高速化＆**17/17** 完全一致、`R2`/`R4` Exact Decode **24.420 / 24.680 tok/s**・**+12.0% / +13.0%**） |
| `cumulative-compute-gl2-cache`（`cumulative-compute-gl2` ＋ Blake3 `RADV_PS5_PROFILE_CACHE_ID` 分離型 `disk_cache` & `VkPipelineCache` UUID） | `H1 + H3` コンパイラ構成を継承 | `cumulative-idle` を継承 | `D2` 単体認定：ウォーム再起動 **157/157（100%）** パイプラインヒット・異プロファイル衝突 **0件**、`R0_cold` 初回TTFT **4,989.2 -> 4,180.8 ms（-808.4 ms / -16.2%）**、17リクエスト総時間 **122,706.39 -> 121,623.09 ms（-1,083.30 ms）**、**17/17** 完全一致 |

各検証の統計詳細：[現行ドライバ再検証](docs/experiments/current-driver-revalidation.md)・[性能JSON](docs/experiments/current-driver-revalidation-performance.json)・[累積プロファイル報告](docs/experiments/hardware-cumulative-idle.md)・[コンパイラ検証報告](docs/experiments/hardware-compiler-qualification.md)・[Submit/Wait検証報告](docs/experiments/submit-wait-qualification.md)。

### クライアント実機検証と既知の制約・未認定範囲

* **MOSS Image**：生成画像12枚すべてが完全一致しメモリプール増大もゼロ。画像生成全体の中央値（制御 `44.855207 s`、H1 `44.862632 s`、H3 `44.839622 s` vs 既存 `44.839066 s`）に実用上の短縮はありません。
* **小規模LLMドライバ差分とCPU参照ゲート**：46,656,000個のGPU出力値（初回シリーズ7,392,000個）がプロファイル間で100%一致し、30分連続サブミット耐久2本（計4,673,547回以上）もエラーゼロで完走しました。一方、**CPU参照NRMSEゲート（初回 `1.159915% > 1%` 上限、拡張6ケース中5ケース）は両プロファイル同等に不通過** です。
* **PS5 Qwen Flash Next（`qwen3.8-flash-next`、Title `PPSA99191`、`n_ctx = 2048`、2026-12-12 .. 2026-12-13）**：スタンドアロンOpenAI互換HTTP/SSEサーバーの17リクエスト実機スイート上で選択式プロファイル `cumulative-gl2-mid-split`・`cumulative-compute-gl2`・`cumulative-compute-gl2-cache` を検証し、全段階で **17/17 Greedy完全一致** を確認しました。`D1B`（`cumulative-gl2-mid-split`）で総時間を `122,706.39 -> 122,247.01 ms`（`-459.38 ms`）、`D3B2`（`cumulative-compute-gl2`）で **`119,476.77 ms`（`-3,229.62 ms`、17/17全リクエスト高速化、Exact-prefix `R2`/`R4` `24.420 / 24.680 tok/s`）** へ短縮し、さらに `D2`（`RADV_PS5_PROFILE_CACHE_ID` によるプロファイル分離型永続シェーダ／パイプラインキャッシュ）単体でウォーム再起動時 **157/157（100%）** キャッシュヒット（異プロファイル誤ヒット0件）・初回 `R0_cold` TTFT **`4,989.2 -> 4,180.8 ms`（`-808.4 ms` / `-16.2%`）**・17リクエスト総時間 `122,706.39 -> 121,623.09 ms`（`-1,083.30 ms`）を達成しました。中立／減速だった試行（`D3A` `122,304.95 ms`、`D3C` `119,668.38 ms`、先行winsysバックオフおよびNIR/ACO再計算試行）はすべて除外しています。
* **未認定範囲と注意事項**：単体カーネルやフェンス問い合わせの短縮は全推論ワークロードの高速化を保証するものではなく、選択式ソース統合はデフォルト有効化を意味しません。`RADV_PS5_PROFILE_CACHE_ID` 未指定時の無分離永続キャッシュは引き続き無効維持となり、中断された1,800秒反復ライフサイクルゲート、一部テールレイテンシ区間、およびフルVulkan CTSは未認定です。

### ブランチ構成・再現手順・ライセンス

* **ブランチとドキュメント**：`main` は選択式共通ドライバ実装・手動検証ツール・技術仕様（[現在のステータス](docs/VULKAN_PROBE_ACTIVE.md)・[検証原則](docs/VULKAN_PROBE_PLAN.md)・[PS5 GPUハードウェア調査](docs/ps5_gpu_hardware_optimization.md)・[ドキュメント索引](docs/README.md)）を保持し、各実験因子と対照群は個別ブランチ（`fix/ps5-completion-snapshot`, `experiment/ai-submit-wait-qualification`, `experiment/hw-*` 等：[実験ガイド](docs/experiments/README.md)・[統合台帳](docs/experiments/hardware-integration-ledger.md)）に分離されています。
* **運用ルール・CI禁止**：[導入手順](docs/GETTING_STARTED.md) に従い、入力リビジョン固定・単一ネイティブGPUオーナー・実機テスト後の元SELF復元を徹底してください。**GitHub ActionsおよびあらゆるCI（`make ci` 含む）の実行は禁止・無効化されています。**
* **ライセンス**：上流継承の GPL-3.0-or-later に加え、各コンポーネントの個別ライセンス（Mesa由来MITパッチ、LGPL-2.1-or-later ブローカ等）が適用されます（[LICENSE](LICENSE)・[NOTICE.md](NOTICE.md)・[UPSTREAM.md](UPSTREAM.md)）。Sony製プロプライエタリSDK、実機バイナリ、認証情報、モデル重み、非公開生キャプチャは一切配布していません。
