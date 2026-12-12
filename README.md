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

Shared driver profiles are selected explicitly via [`driver/mesa/build_profile.py`](driver/mesa/build_profile.py) against the [driver integration contract](docs/driver_integration_contract.md) (persistent shader/pipeline caches remain disabled in production):

| Profile / Mechanism | Fixed 15-block 256x256 FP16->F32 GPU time (Wave32 / Wave64) | Matrix <=5% noninferiority | Key completion / generic result |
| --- | ---: | ---: | --- |
| `H1` (packed-half select before F32 widening) | **-12.824% / -14.254%** | 23/24 (1 inconclusive) | 1,048,576 half-encoding diagnostic outputs exact |
| `H3` (conservative late LICM addressing) | **-8.002% / -12.743%** | 24/24 | Exact integer, copy, and reference GEMM readbacks |
| `cumulative-idle` (`H1 + H3` + sequence-checked cached idle completion) | **-19.182% / -24.056%** (initial 5-pair: -19.28% / -23.08%) | 24/24 | Completed-fence hot query median **350.306 ns -> 31.585 ns** (**-90.953%**); 33/42 generic metrics noninferior, 9 inconclusive, 0 regressions >5% |

Detailed statistical cohorts and intervals: [current driver revalidation](docs/experiments/current-driver-revalidation.md), [performance JSON](docs/experiments/current-driver-revalidation-performance.json), [cumulative report](docs/experiments/hardware-cumulative-idle.md), [compiler qualification](docs/experiments/hardware-compiler-qualification.md), and [submit/wait qualification](docs/experiments/submit-wait-qualification.md).

### Downstream Client Validation & Known Limits

* **MOSS Image**: 12/12 generated images bit-identical with zero warm pool growth; whole-image medians (`44.855207 s` control, `44.862632 s` H1, `44.839622 s` H3 vs `44.839066 s` existing) show no practical whole-image speedup.
* **Small-LLM driver delta & CPU-reference gate**: 46,656,000 compared GPU output values (7,392,000 in the initial series) match 100% across driver profiles, and two 30-minute continuous-submission soaks (4,673,547+ submissions) passed with zero errors. However, **5 of 6 expanded LLM CPU-reference cases fail equally on both profiles** (initial NRMSE `1.159915% > 1%` limit).
* **PS5 Qwen Flash Next (`qwen3.8-flash-next`, Title `PPSA99191`, `n_ctx = 2048`, 2026-12-12)**: adopts revision `872cc1264ad8ba5d6b888b092968fa5858a38c58` (`cumulative-idle`, persistent shader caches disabled) for its standalone OpenAI-compatible HTTP/SSE server (**17/17** exact greedy parity; `183,169.0 -> 122,706.4 ms` 17-request suite total, `25.290 tok/s` warm exact-prefix decode, and `25.70 tok/s` 761-token prefill via application-layer optimizations). Two additional driver rebuilds screened on that live 17-request HTTP suite — winsys spin/adaptive-backoff + 2 MiB CS chunk reuse (`150,884.5 -> 151,349.0 ms`, `+464.6 ms`) and NIR vector half-select + ACO bounded two-use recompute (`150,884.5 -> 150,860.6 ms`, `-23.8 ms`) — preserved **17/17** parity but remained neutral once GPU boundaries were request-scoped (<1.5 ms and <20K dwords per split) and were not adopted.
* **Unqualified scopes**: microbenchmark or fence-query gains do not imply universal inference speedup, and selectable source integration does not change default activation. Shared compiler UUIDs keep persistent-cache release unqualified; the interrupted 1,800-second repeated-lifecycle gate, unresolved tail intervals, and full Vulkan CTS remain unqualified.

### Branches, Reproduction & License

* **Branches**: `main` integrates selectable shared-driver profiles, manual qualification tools, and maintained documentation ([active status](docs/VULKAN_PROBE_ACTIVE.md), [validation principles](docs/VULKAN_PROBE_PLAN.md), [hardware study](docs/ps5_gpu_hardware_optimization.md), [docs index](docs/README.md)). Isolated factor/control branches (`fix/ps5-completion-snapshot`, `experiment/ai-submit-wait-qualification`, `experiment/hw-validation`, `experiment/hw-mixed-fma`, `experiment/hw-q4-loads`, `experiment/hw-combined`, `experiment/hw-cumulative-idle`, etc.) are indexed in the [experiment guide](docs/experiments/README.md) and [integration ledger](docs/experiments/hardware-integration-ledger.md).
* **Workflow & CI prohibition**: follow [getting started](docs/GETTING_STARTED.md) with pinned inputs, a single active native GPU owner, and restoration of the original SELF after console tests. **GitHub Actions and all CI (`make ci`) are strictly disabled and prohibited.**
* **License**: inherited GPL-3.0-or-later notices apply alongside component-specific licenses (Mesa MIT patches, LGPL-2.1-or-later broker); see [LICENSE](LICENSE), [NOTICE.md](NOTICE.md), and [UPSTREAM.md](UPSTREAM.md). No proprietary Sony SDK, console runtime binary, credential, model weight, or raw capture is distributed here.

---

## 日本語

**[mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan) から派生した非公式ダウンストリームリポジトリであり、画像生成およびLLM推論向けの再利用可能な PS5 Vulkan / RADV ドライバ改善を扱います。**

ベースとなるPS5 Vulkanドライバ・ハードウェアプローブ・ネイティブツール群は上流の [mihawk-99/PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan)（`f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed`）および [mihawk-99/PS5_Mesa](https://github.com/mihawk-99/PS5_Mesa)（Mesa 26.2.0 `1ba9874f478657ccf6da72ce55f0260164cc0bd0`）に由来します（帰属と責務境界は [UPSTREAM.md](UPSTREAM.md)・[DOWNSTREAM.md](DOWNSTREAM.md) を参照）。RADVは各PS5タイトルへ静的リンクされる構成であり、PC用ドライバの導入やPS5ファームウェアの改変は行いません。

### 統合済み選択式ドライバプロファイルと単体実測効果

共通ドライバプロファイルは [ドライバ統合契約](docs/driver_integration_contract.md) に基づき [`driver/mesa/build_profile.py`](driver/mesa/build_profile.py) で明示的に選択します（本番環境での永続シェーダ／パイプラインキャッシュは無効維持）：

| プロファイル / 機構 | 固定15ブロック 256x256 FP16->F32 GPU時間短縮（Wave32 / Wave64） | 行列 <=5% 非劣性判定 | 完了同期・汎用検証結果 |
| --- | ---: | ---: | --- |
| `H1`（F32拡張前のpacked-half選択畳み込み） | **-12.824% / -14.254%** | 23/24（1件不確定） | 1,048,576個のhalfエンコード診断出力が完全一致 |
| `H3`（保守的後期LICMアドレッシング） | **-8.002% / -12.743%** | 24/24 | 整数・コピー・参照GEMM読み戻しが完全一致 |
| `cumulative-idle`（`H1 + H3` ＋ 順序再確認付きアイドル完了キャッシュ） | **-19.182% / -24.056%**（初回5組：-19.28% / -23.08%） | 24/24 | 完了済みフェンス問い合わせ相当中央値 **350.306 ns -> 31.585 ns**（**-90.953%**）、汎用42指標中33件非劣性・9件不確定・5%超悪化0件 |

各検証の統計詳細：[現行ドライバ再検証](docs/experiments/current-driver-revalidation.md)・[性能JSON](docs/experiments/current-driver-revalidation-performance.json)・[累積プロファイル報告](docs/experiments/hardware-cumulative-idle.md)・[コンパイラ検証報告](docs/experiments/hardware-compiler-qualification.md)・[Submit/Wait検証報告](docs/experiments/submit-wait-qualification.md)。

### クライアント実機検証と既知の制約・未認定範囲

* **MOSS Image**：生成画像12枚すべてが完全一致しメモリプール増大もゼロ。画像生成全体の中央値（制御 `44.855207 s`、H1 `44.862632 s`、H3 `44.839622 s` vs 既存 `44.839066 s`）に実用上の短縮はありません。
* **小規模LLMドライバ差分とCPU参照ゲート**：46,656,000個のGPU出力値（初回シリーズ7,392,000個）がプロファイル間で100%一致し、30分連続サブミット耐久2本（計4,673,547回以上）もエラーゼロで完走しました。一方、**CPU参照NRMSEゲート（初回 `1.159915% > 1%` 上限、拡張6ケース中5ケース）は両プロファイル同等に不通過** です。
* **PS5 Qwen Flash Next（`qwen3.8-flash-next`、Title `PPSA99191`、`n_ctx = 2048`、2026-12-12）**：リビジョン `872cc1264ad8ba5d6b888b092968fa5858a38c58`（`cumulative-idle`、永続シェーダキャッシュ無効）を基盤ドライバとして採用し、スタンドアロンOpenAI互換HTTP/SSEサーバーで **17/17 Greedy完全一致** 稼働を確認（アプリ層最適化との組み合わせにより17リクエスト総時間 `183,169.0 -> 122,706.4 ms`、フルウォームExact-prefix `25.290 tok/s`、761-tok長文Prefill `25.70 tok/s`）。同17リクエスト実機スイート上で追加検証した winsysスピン/適応バックオフ＋2 MiB CSチャンク再利用（`150,884.5 -> 151,349.0 ms`、`+464.6 ms`）および NIR vector half-select + ACO bounded two-use recompute（`150,884.5 -> 150,860.6 ms`、`-23.8 ms`）は、リクエスト単位GPU境界集約後（1 split < 1.5 ms・< 20K dwords）では **17/17** 完全一致ながら性能中立のため不採用とし、`cumulative-idle` ベースラインを維持しています。
* **未認定範囲と注意事項**：単体カーネルやフェンス問い合わせの短縮は全推論ワークロードの高速化を保証するものではなく、選択式ソース統合はデフォルト有効化を意味しません。共有コンパイラUUIDに伴う永続キャッシュ公開、中断された1,800秒反復ライフサイクルゲート、一部テールレイテンシ区間、およびフルVulkan CTSは未認定です。

### ブランチ構成・再現手順・ライセンス

* **ブランチとドキュメント**：`main` は選択式共通ドライバ実装・手動検証ツール・技術仕様（[現在のステータス](docs/VULKAN_PROBE_ACTIVE.md)・[検証原則](docs/VULKAN_PROBE_PLAN.md)・[PS5 GPUハードウェア調査](docs/ps5_gpu_hardware_optimization.md)・[ドキュメント索引](docs/README.md)）を保持し、各実験因子と対照群は個別ブランチ（`fix/ps5-completion-snapshot`, `experiment/ai-submit-wait-qualification`, `experiment/hw-*` 等：[実験ガイド](docs/experiments/README.md)・[統合台帳](docs/experiments/hardware-integration-ledger.md)）に分離されています。
* **運用ルール・CI禁止**：[導入手順](docs/GETTING_STARTED.md) に従い、入力リビジョン固定・単一ネイティブGPUオーナー・実機テスト後の元SELF復元を徹底してください。**GitHub ActionsおよびあらゆるCI（`make ci` 含む）の実行は禁止・無効化されています。**
* **ライセンス**：上流継承の GPL-3.0-or-later に加え、各コンポーネントの個別ライセンス（Mesa由来MITパッチ、LGPL-2.1-or-later ブローカ等）が適用されます（[LICENSE](LICENSE)・[NOTICE.md](NOTICE.md)・[UPSTREAM.md](UPSTREAM.md)）。Sony製プロプライエタリSDK、実機バイナリ、認証情報、モデル重み、非公開生キャプチャは一切配布していません。
