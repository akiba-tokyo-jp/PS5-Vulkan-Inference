# PS5生成AI向けGPU高速化・ドライバ最適化仕様

> Development update, 2026-10-21: the owner subsequently authorized PS5
> development and validation, limited to the common Vulkan driver. The
> research-only scope below is the original proposal. Current completion-path
> changes, measured results and qualification limits are tracked in
> [driver qualification](experiments/submit-wait-qualification.md). Application
> FFN/kernel tuning and the other proposed branches are not thereby implemented.
> The bounded driver qualification has now been executed and the original
> MOSS restored. Its report records the failed LLM CPU-reference gate and
> unresolved tail acceptance; the optional fast path remains unadopted.

調査日：2026-10-21 JST。対象：既存WAI画像生成、別プロジェクトのMOSS Image、今後のLLM推論。

## 1. 結論と今回の範囲

**現行のVulkan＋PS5版RADV＋ACOを維持し、実形状に特化した行列積・Attention・メモリ配置を先に改善する。** 固定ハードウェアへの特化は合理的だが、PS5をPC向けNAVI21そのものとして扱わず、PS5の命令差分、共有メモリ、数値条件を特化対象にする。ドライバー更新だけによる短縮率は未測定であり、約束できない。

WAIの117.600秒は、保存記録にあるV16・1024×1024・20 steps・LoRA＋OpenPoseの**ウォーム1枚**として条件を特定できた。最新ビルドの反復平均には置き換えない。MOSSの既存GPU計測は行列積とAttentionの優先度を裏付けるが、異なるモデル・4 stepsの値をWAIの20 stepsへ外挿しない。

今回はソースと保存済み記録の読取、公開資料の比較、仕様・証拠要約の作成だけを行う。ドライバー、シェーダー、アプリの演算実装は変更しない。PS5への接続・起動・停止・配置・ログ取得・生成・ベンチマークは行わない。MOSS完了を記録から推定して実機作業を解禁せず、所有者の完了確認を待つ。GitHub Actionsを含むCIは起動しない。新規privateリポジトリは初回push前にActionsを無効化した。

### 証拠の区分

| 表記 | 意味 |
| --- | --- |
| 公開仕様 | Sony・AMD・Khronos・各OSS作者の公開情報。現在のアプリでの成功を意味しない |
| コード確認 | 調査対象のソースに実装がある。ビルド・配備・全入力での成功とは別 |
| 既存実測 | 以前の利用者環境で保存された記録を今回読んだもの。今回の実機測定は0件 |
| 未確認 | 根拠や必要な実測が不足。対応・非対応の断定をしない |
| 提案／仮定計算 | 今後の実験仕様・採否基準・条件付き見積もり。実績や性能保証ではない |

既存実測の抽出値・条件・元ファイルのSHA256は[証拠要約](evidence/ps5-ai-gpu-research-20261021.json)に保存する。元のprivate prompt、画像、認証情報、接続先、実機由来の非公開バイナリは収録しない。

## 2. 現行GPU実行環境

### 2.1 構成図

```mermaid
flowchart TD
  H[Windows: ビルド・API中継・PNG受信] --> A[PS5 nativeアプリ / stable-diffusion.cpp]
  A --> C[PS5 CPU: CLIP / Qwen・制御・重み管理]
  A --> G[GGML Vulkan: graph・tensor・pipeline]
  G --> R[静的リンクPS5 RADV / Vulkan runtime]
  S[GLSLからビルドしたSPIR-V] --> R
  R --> N[NIR最適化 → ACO → PS5互換GPU命令]
  N --> W[PS5 winsys: Direct memory・submit・fence・cache]
  W --> O[公開OSSの宣言で呼ぶ既存AGC / kernelサービス]
  O --> Q[現移植ではgraphics ringへ直列submit]
  Q --> GPU[PS5カスタムAMD GPU]
  C <--> M[CPU/GPU共有GDDR6・Direct pool]
  GPU <--> M
  A --> V[VideoOut: 表示・flip・専用表示領域]
  P[将来のLLMアプリ / llama.cpp等] -. 採用版とGPU実績は別途確定 .-> G
```

Windowsでlearned推論を行ったという記録ではない。現行WAIはPS5 CPUでCLIP、PS5 VulkanでUNet・ControlNet・TAESDXLを実行する。MOSSのQwenはCPU経路、DiT・Attention・VAEはVulkan経路である。これと汎用LLMのGPUチャット機能の実証は分ける。

OSは専用のFreeBSD系環境で、Linuxのamdgpu/KFDをそのまま利用する構成ではない。正確な現在のカーネル内部版は未確認。画面出力は既存VideoOut系サービス、推論はRADV内のcompute処理であり、表示形式修正をAI演算性能向上と数えない。PC用AMD Adrenalinをインストールして置換する方式は採用しない。

### 2.2 バージョンとビルド来歴

| 対象 | 調査で確認できた版・構造 | 限界 |
| --- | --- | --- |
| PS5_Vulkan | import `f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed` | probeとドライバー構築基盤。WAIアプリ自身ではない |
| PS5_Mesa / RADV | Mesa **26.2.0**、pin `1ba9874f478657ccf6da72ce55f0260164cc0bd0` | upstream mainやPC配布版を指す値ではない |
| ACO / NIR | 上記Mesaコミット内。ACOの独立した製品版番号はない | ACO/NIR変更はMesa pinとビルド設定で識別する |
| native SDK fork | ビルド記録は `b83202be73e930050e00de0f1b4d9ec46c0391bf`、公開v0.42ベース | 初期lockのPayloadSDK `b5efad5…`、別用途v0.44と混同しない |
| ホストツール | LLVM/Clang 23.1.3、SPIR-V Translator 23.1.2、SPIRV-Tools 2026.4.1 | ホスト依存。ターゲットRADVのLLVM shader backendはOFF、ACOを使用 |
| stable-diffusion.cpp | 初期lock `8cd731e7b4667eb8f40a153315b9a7125d09a58d`＋ローカル生成ソース／overlay | WAI V16/V18・MOSSは別の変更集合。初期lockだけでは最終SELFを再現できない |
| Vulkan公開範囲 | forkはVulkan 1.4を広告、正式conformance versionは0.0.0.0 | 作者のCTS報告をKhronos認証取得や全機能成功と読み替えない |
| LLM | lockにPS5LM、ローカル比較資料に別forkとllama.cppの参照あり | 配備済みLLMの正確なcommit・SELF・モデル・tokens/sは今回の資料から確定しない |

確認箇所：作業環境の `dependencies.lock.json`、`docs/radv-build.md`、`cmake/ps5-engine/vulkan_icd_bridge.cpp`、`native/native_wai_controlnet_v16/ggml/ggml-vulkan.cpp`、MOSS overlay。Mesaは[固定コミット](https://github.com/mihawk-99/PS5_Mesa/tree/1ba9874f478657ccf6da72ce55f0260164cc0bd0)、構築基盤は[PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan/tree/f410e67a0241b3e8edcdbcd2a9b285dfc4a412ed)を参照。

RADVは `libvulkan_radeon.ps5.a` をnativeアプリへ静的リンクし、ICD bridge経由で呼ぶ。デスクトップの共有libvulkan／ICD JSON差替え方式ではない。ドライバー更新にはリンクし直したアプリと成果物SHA256の対応が必要になる。

### 2.3 ハードウェアと利用可能機能

通常PS5の公開仕様はRDNA 2系カスタムGPU、最大2.23GHz、約10.3TFLOPS、GDDR6 16GB、帯域448GB/s。いずれも公称値で、アプリが16GB全量や448GB/sを占有できる意味ではない。PS5 Proへ同じ性能表を適用しない。[Sony公式仕様](https://blog.playstation.com/2020/03/18/unveiling-new-details-of-playstation-5-hardware-technical-specs/)

| 機能 | 状態の分類 | 根拠と運用仕様 |
| --- | --- | --- |
| FP32 compute | 実装済み・既存実測あり | WAIの基準演算。MOSSのQ4／LoRA累積もF32を維持 |
| FP16 storage・shaderFloat16 | 実装済み・既存実測あり | 現起動能力／MOSSで使用。保存精度・演算入力・累積精度を別々に記録 |
| FP16累積の全面採用 | 未採用・既存試験で不合格 | 旧MOSS Q4ゲートで41/153不一致、max abs 0.0947755。FP16対応だけでは数値成功にならない |
| packed FP16演算 | コンパイラ実装あり、形状ごとの速度未確認 | 半精度値の使用が常に2倍速を意味しない。最終ISA、変換数、F32累積の費用を調べる |
| INT8型／整数dotのAPI | 実装あり | `shaderInt8`／integer-dot APIの存在と、加速プロパティを区別 |
| 高速INT8 packed dot | 現PS5プロファイルでは非提供 | winsysは `has_accelerated_dot_product=false`。既知の命令差分があるので能力を偽装しない。低水準の全命令を今回再測定したわけではない |
| Q4_K等の量子化 | 実装済み・MOSS既存実測あり | パック重みの解凍＋積和。INT4 tensor unitの利用を意味しない |
| BF16 native shader | 現RADVでは未提供 | Mesaの拡張公開条件がGFX11以上、現PS5互換プロファイルは対象外。BF16保存値の変換可能性とは別 |
| cooperative matrix / WMMA / CDNA MFMA | 現プロファイル非対応 | RADVのcooperative matrix公開条件はGFX11以上。RDNA3/CDNA用行列命令をPS5 RDNA2系で使う設計は不可。未公開の独自命令の有無は未確認 |
| subgroup・shuffle・reduce・Wave32/64 | 実装あり、選定は個別検証 | 能力queryと生成ISAで実サイズを確認。既存backendはsubgroupSizeControlを無効にする経路もあり、APIに値を指定するだけでは保証されない |
| LDS・VGPR・scratch | 実装あり | tileごとの占有とspillを確認。winsysはflat scratchを無効化しbuffer経由へ回避。PCの安全仮定に戻さない |
| GPU timestamp | 既存MOSS実測あり | 当該queueでvalidBits64、period10ns。別SELF・firmware・queueは再確認が必要 |
| GPU性能カウンター | 現移植で未提供 | `has_perf_counters=false`。GPU使用率%、実GDDR帯域、実クロックの連続値は未測定 |
| 複数queue・timeline | API実装あり | timelineはbinary sync上のruntime処理。queue数と同時実行能力を同一視しない |
| 真の非同期Compute | 現移植では未実装 | compute/transferもgraphics ringへsubmitして直列化。PS5の別compute queueへの安全な公開制御は未確認 |
| CPU/GPU共有メモリ | 実装済み・既存実測あり | UMAとして `has_dedicated_vram=false`、all_vram_visible。CPU mappingとGPU VAは管理が必要 |
| Shader/Pipeline Cache | Mesa実装あり | アプリの永続VkPipelineCache運用・実際のhit率は未確認。モデル／conditioning cacheとは別 |

「現プロファイル非対応」はソフトウェア公開条件まで確認した分類である。BF16や高速INT8の全シリコン仕様を独自に確定したという主張にはしない。命令差分の根拠は[PS5 winsys](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c)、拡張の条件は[physical device実装](https://github.com/mihawk-99/PS5_Mesa/blob/1ba9874f478657ccf6da72ce55f0260164cc0bd0/src/amd/vulkan/radv_physical_device.c)。

### 2.4 コンパイル・キャッシュ・メモリ・同期

SPIR-VからNIRを経てACOが命令選択・レジスター割当・スケジューリングを行う。PS5版はGFX10.3/NAVI21のコンパイラ互換モデルに、GC10.1.3系の実際の差分を取り込む。デバイス名を見てPC用命令一式を解禁してはいけない。[RADVの構成](https://docs.mesa3d.org/drivers/radv.html)、[PS5版Mesaの説明](https://github.com/mihawk-99/PS5_Mesa)

キャッシュは少なくとも、①ビルド済SPIR-V、②プロセス内pipeline、③Mesa shader disk cache、④アプリが保存するVkPipelineCache、⑤モデル重み・conditioning・graphの再利用を別のものとして扱う。Mesaのdisk cacheとpipeline cache処理は存在するが、WAI117.6秒の③④のhit/miss件数は記録されていない。forkのファイル処理対策を再実装する前に現実装を確認する。将来の永続キーはMesa/ACO pin、shader hash、specialization、device/driver UUID、pipelineCacheUUID、数値モードを含め、異なるABIのデータを混用しない。[Khronos pipeline cache資料](https://docs.vulkan.org/samples/latest/samples/performance/pipeline_cache/README.html)

Direct poolは重み・workspace・CPU借用領域を持つ。WAIでは512MiB region、shader／descriptorには32bit VA窓の制約があり、総容量以外に最大連続空き・配置・寿命が重要である。物理共有だからといってCPUポインターをGPUポインターへ無条件に流用しない。GPU完了前の解放、非同期実行中のcache書換えは不可。

現在のwinsysはsubmit前のcache処理とmarker/fenceの観測を持つ。native経路にはCLFLUSHOPT＋MFENCEが既にある。共有メモリのcoherence観測はVulkanのexecution/memory dependencyや所有権管理を不要にしない。待機のCPU wallにはGPU演算が含まれるため、fence wait全体の削除やbarrier省略を改善案にしない。

## 3. 保存済み性能と比較基準

### 3.1 WAI 117.600秒の固定条件

| 項目 | 確認値 |
| --- | --- |
| 構成 | WAI V16、WAI-Illustrious-SDXL v17.0、1024×1024 |
| 生成 | 20 steps、CFG5、Euler ancestral `euler_a`、seed20261018 |
| 追加条件 | 漫画LoRA強度1・monochrome無効、OpenPose ControlNet強度1 |
| 入力 | 同一prompt/negative、サイズ対応の同一control画像。private fixtureは別保管 |
| 実行 | PS5 CPU CLIP、Vulkan UNet/ControlNet/TAESDXL、FP32演算 |
| メモリ | Direct予約9,879,683,072B＝9422MiB、推論予算8.75GiB |
| cache | 同一プロセスで256→1024実行後、同じ1024条件を再度生成。model_loaded_before=true、CLIP0.00秒 |
| 時間 | native `generation_seconds=117.599516`、表示丸め117.600秒、n=1 |
| 内訳の観測 | UNet graph call76.813秒、ControlNet32.135秒・20回。内部待機込みCPU wall |
| 検査 | 非有限値0、CFG fallbackなし、CPU CLIP借用残量0、PNGは保存済み1024基準と全バイト一致 |

PNG SHA256は `98eaa144fa64e8160352709df84f34420249d09023f03e108682d95de9dd8b0d`。原記録の条件は作業環境の `docs/optimization-20261019.md` と同名evidence JSONで確認した。モデル／LoRA／controlファイルの完全hash、当時のshader cache状態、実クロック・温度は本要約だけでは揃わないため、新しい再現実験のmanifestで補う。

| 保存済み1024条件 | 秒 | 比較上の意味 |
| --- | ---: | --- |
| V10 app-cold | 184.026332 | モデル未読込、n=1、OS disk cacheは未flush |
| V16 app-cold | 161.397149 | 同じユーザー生成条件、n=1。割当・CFG fallback等も変わった構成全体 |
| V16 256後の1024、conditioning miss | 132.951936 | モデル読込済み、CLIP15秒。完全warmとは異なる |
| V16 次の同じ1024、conditioning hit | 117.599516 | 今回の歴史的warm参照値 |

184.026→161.397の約12.3%はアプリ変更群を含む単発観測。117.6との差をドライバーだけの効果にしない。現在はWAI V18等の変更があり、別カタログの124.176～124.446秒やIP＋mask等の別条件も存在する。これらを同じ比較系列へ混ぜない。将来は**V16参照系列と現行版の新基準系列**を別IDで管理する。

UNet76.813秒とControlNet32.135秒は排他的なGPU時間ではない。単純に加算して残差をCPUオーバーヘッドと断定できない。117.6秒だけからGPU使用率や実効TFLOPSは計算できない。warmではCLIPが0秒なので、CPU CLIPのGPU移行はこのケースの主要短縮策にならない。

### 3.2 MOSS：別ワークロードで確認された優先対象

保存済み `moss-dit-gpu-profile-20261021.md/.json` の1024・完全DiT forward 2回のGPU区間は19.831548秒。これは**前段のDiT optimization mask15、追加kernel導入前**のprofileであり、全生成や全4 forwardの排他的内訳ではない。

| GPU親演算の分類 | 秒 | サンプル区間内割合 |
| --- | ---: | ---: |
| FFN up/gate＋down | 7.962438 | 40.15% |
| Flash Attention | 5.039632 | 25.41% |
| QKV | 2.975969 | 15.01% |
| Attention出力O | 0.995355 | 5.02% |
| LoRA down/up＋付随処理 | 1.263481 | 6.37% |
| RMS単体 | 0.324258 | 1.64% |

shader種別の行列積66.56%は同じtimestampの別分類であり、この表に足さない。256ではAttention約5%だったため、1024の優先度は小画像だけでは決めない。

同一coreのoptimization mask0→15で51.146425→47.760891秒、6.62%短縮した既存単発比較がある。4 Euler steps／CFG1／seed20261020、Q4_K main、rank144 F32 adapter、専用sigmasの**MOSS専用条件**である。実装済みはtext projection・2 refine層・RoPEの生成内再利用、SiTU、norm/modulation/residual、Q/K RoPE、LoRA ADD・pack等。

さらに読取時点の最新資料 `moss-dit-kernels-20261021.md/.json` は、optimization15へ**別のkernel mask15＋対象Attentionのoccupancy調整**を追加した既存実績を報告している。FFN/QKV/OのGEMM単位Q4→F16一時展開＋F32累積、LoRA vec4、512-lane RMS融合、限定shared-KV Attentionが実装済みになった。

| 追加kernelの比較系列 | 256後の1024初回 | 同プロセスの次の1024 | 2観測の平均 |
| --- | ---: | ---: | ---: |
| 同時期に再測定した旧版 | 47.800313秒 | 47.162467秒 | 47.481390秒 |
| 追加kernel15＋FA occupancy調整 | 45.415880秒 | 44.839066秒 | 45.127473秒 |

平均の差は4.96%だが、cache状態の異なる初回1024と次の1024をまとめた順次2観測平均であり、交互A/B・温度統制・同一warm条件の反復統計ではない。各位置同士でも比較する。元のLDS制限を残したshared-KV案は平均51.578863秒へ悪化して棄却され、対象経路だけ制限を外した版が採用された。**shader資源設定の改良でありdriver改造ではない。**

旧版と追加kernel版のPNGは不一致で、1024のMAE3.5000/255・PSNR28.91dBという差がある。既存gate＋追加20 GPU検査は成功したが、同画質・任意prompt・長期安定性は未確認。owned Directの高水位・生成後残量は96MiB増、物理予約は不変。既存実績を今回の実装や新規提案の効果に再計上しない。Q4 GEMM本体の更なるepilogue融合は残る候補である。最新kernel15のoperator別GPU profileはこの前段表からは分からず、再測定を先行させる。

当該profile版のDiT submit driver呼出合計0.033984秒はDiT部分だけで、47.777175秒の全生成の約0.0711%に相当する。直接AGCでその区間を全部0にできると仮定しても、その観測範囲の短縮上限は約34ms。fence wait40.313510秒はGPU計算待ちを含む。AGCで全GPU実行時間が変わらない限り、40秒を削除できる根拠にはならない。

過去のFFN chunk2048は約8.03%遅く、F16 LoRA storageは約637.875MiB節約と約1.55%の時間増を記録した。Wave32/WG256のVGPR削減でも速度改善が得られず、BK64/Wave64変更は約1.78%遅い旧測定がある。**より小さいレジスター数・半精度化・大きいtileが必ず速い、とはしない。** 最新の限定kernel選択の成功も、他形状や任意のoccupancy設定の成功には一般化しない。

### 3.3 ボトルネックの判定

| 対象 | 確認できたこと | 未確認／次の測定 |
| --- | --- | --- |
| WAI | UNet/ControlNet呼出が大きい。初回はCLIP・重み準備もある | operator別GPU時間、実帯域、算術効率、pipeline compile回数 |
| 断片化 | 旧WAIで160MiB要求、総空き762.53MiB、最大連続152MiBの失敗記録 | 最新版のサイズ往復・LoRA切替時の最大連続空き |
| MOSS | 前段サンプルGPU区間のGEMM・Attentionが支配的。最新限定kernelの追加短縮も記録あり | kernel15での再profile、全forward、反復分布、独立寄与と品質 |
| 同期・CPU | 一部ログfsyncの過大負担は既に修正済み | CPU記録・GPU idle・実依存待ちの分離。既存修正を再提案しない |
| GPU使用率・帯域 | 純GPU timestampは取得実績あり | busy率、DRAM counter、実効TFLOPSは未測定。時刻計測からbusy率を捏造しない |
| LLM | Vulkan実装や公開PS5LMの参照はある | 当環境の採用binary、offload率、prefill/decode、KV量、tokens/sは未確定 |

## 4. ドライバー・実行基盤の比較

| 方式 | 現状・前提 | 再利用と費用 | 性能の見込み／判断 |
| --- | --- | --- | --- |
| Vulkan＋RADV＋ACO | 現行の生成実績あり。PS5 winsysと命令差分を既に実装 | GGML graph・shader・数値gateを維持。形状特化kernelの追加は比較的局所的 | 第一選択。ISA・帯域・dispatchを測って改善。ドライバー更新だけの倍率は未測定 |
| AGC直接Compute | 既存RADVもAGC submitを利用。専用native経路の必要部品は一部公開 | shader metadata、register、descriptor、VA、barrier、fence、cache、エラー処理を新backendが負担 | 同じ命令ならGPU演算の自動高速化はない。CPU submitが支配的な場合だけ検証価値 |
| ROCm／HIP | PS5は公式対応表外。PS5 OS向けHSA/HIP runtimeを確認できない | runtime、queue、signal、code-object loader、メモリ・例外・OS backendの移植が必要 | 大規模研究。既存カーネル取得目的だけでは費用に見合いにくい。性能倍率は未確認 |
| HIPIFY等ソース変換 | CUDA C++→HIP C++の変換手段は公開 | CUDA固有API、warp、ライブラリを手直し。HIP変換だけではPS5 runtime問題は解決しない | アルゴリズム／tile設計の参考や限定移植向け |
| ZLUDA等バイナリ互換 | 公開CUDA互換プロジェクトは存在 | API/ABI、PTX変換、ライブラリ、メモリ／同期／OS runtimeを広く維持する必要 | PS5動作の根拠なし。少数AI演算のための独自全面開発は非推奨 |

### 4.1 Vulkan＋RADV＋ACOの改善仕様

ACO/NIRでは、実shaderごとにSPIR-V・最終ISA・VGPR/SGPR・LDS・scratch・load/store・変換命令を比較する。F16 storage＋F32 accumulation、Q4解凍との融合、ベクトルload、定数展開を優先する。ソースpinだけを新しくして性能が上がったとみなさない。未対応dot／WMMA命令を有効化する変更は禁止する。

Wave32/64・workgroup・tile・split-Kはモデル形状別に少数候補を選ぶ。head128／tokens4202等の固定形状ではspecializationによる分岐除去・unrollを比較できるが、spill・LDS増・occupancy低下も測定する。subgroup境界を越える還元の正しさ、tail、非連続tensorを維持する。[AMD RDNA指針](https://gpuopen.com/learn/rdna-performance-guide/)、[occupancyの注意点](https://gpuopen.com/learn/occupancy-explained/)、[Khronos specialization資料](https://docs.vulkan.org/samples/latest/samples/performance/specialization_constants/README.html)

cacheの改善はcold compile・再起動をまたぐ再利用を対象とし、既にcompileがないwarmの短縮は期待しない。非同期Computeは現状のqueue数を増やすだけでは実現しない。まず単一ring上の不要なsubmit・copyを減らす。別hardware queueは公開された安全な所有権・依存・復旧方法を確認できるまで保留する。

UMAの最適化は、一度用意した重みのGPU可視配置維持、workspaceの事前確保、実buffer範囲によるalias検査、GPU完了後の再利用を中心にする。ゼロcopy化はCPU cache処理とGPU競合を含む実測で採用する。全barrier削除やCPUポインターの単純な別名化はしない。

### 4.2 Sony AGC直接利用の実現範囲

公開PS5版RADVが利用するnativeサービスを、公開OSS宣言と既存環境の正当な実行権限の範囲で呼ぶ限定backendは、**設計上の研究候補**になる。Vulkanを経由しないdispatchには、compute shader binaryとPS5用metadata、resource binding、command buffer、同期・cache管理が揃う必要がある。Sony非公開SDKの入手や転載を前提にしない。

[opengnm-psbc](https://github.com/PS4-OpenGNM/opengnm-psbc)はSPIR-V→NIR→ACOの公開コンパイル経路を持つ。ただしREADMEの具体的な実機確認はPS4のVS/PSで、PS5 compute全体の検証ではない。PS4のGNMコンテナ／CsShaderをPS5 AGCへそのまま渡せると断定しない。PS5 compute metadataと命令の適合は別gateにする。

共存は最初に**排他的な逐次backend切替**で行う。Vulkanとnativeが同じ資源を同時に書かない。external memory/semaphore相互運用の公開契約が確認できない限り、VkBufferやfenceを私的に流用しない。最初の比較は独立bufferのGEMM一つとし、同じshader/ACO生成コード・dtype・layout・入力・GPU時間を揃える。差がCPU記録時間だけか、GPUの命令・配置まで変わったのかを分ける。GGML graph全体の移行は高難度であり、限定kernel以上へ広げる前に採否判定する。

### 4.3 AMD ROCm / HIP

調査時のAMD公開資料ではROCm Core SDK 10.1.0が掲載されている。HIP等のcomponent版番号は別管理である。Linux／Windows等の対応機種のソフトウェアであり、PS5専用ドライバーの配布を意味しない。[AMD release notes](https://rocm.docs.amd.com/en/latest/about/release-notes.html)、[互換表](https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html)

native Linuxの標準構成はamdgpuと `/dev/kfd`／`/dev/dri` を使う。Windows/WSLは別backendで、これらのLinuxノードをPS5に作るだけでは動作しない。[AMDのruntime前提](https://rocm.docs.amd.com/en/latest/install/docker-containers.html)

必要な移植範囲は①HSA/ROCrまたは代替backend、②HIP APIとstream/event/launch、③PS5向けcode object・loader・kernel ABI、④queue/doorbell/signalsまたはAGC変換、⑤memory/atomic/coherence、⑥障害処理、⑦BLAS等の依存群。RDNA/CDNAやwave、MFMA依存のrocBLAS/Composable Kernel/Triton等のbinaryをPS5へ無変更で持ち込む案は成立を確認できない。

再利用するなら、対応ライセンスを確認した単一演算の数式・tiling・load方式をGLSL/SPIR-Vへ手移植する方を先に評価する。ROCm全移植は人月単位以上の研究になり得るが、これは未見積もり要素が大きい工数感であり確約ではない。限定Vulkan kernelは一演算単位で中断・比較でき、現在の画像生成を維持しやすい。

### 4.4 CUDA互換・変換の評価

[HIPIFY](https://github.com/ROCm/HIPIFY)はソース変換手段で、CUDA用binaryをそのままPS5で実行するruntimeではない。[ZLUDA](https://github.com/vosen/ZLUDA)は非NVIDIA向け互換方式の公開例だが、その性能説明をPS5の保証として引用しない。cuBLAS/cuDNN/NCCL等のAPIカバレッジ、PTX版、動的コード生成、atomic、streamの意味、PS5 OSへの適合は個別問題である。

CUDA専用実装の保有量が非常に多く、長期の共通runtime維持費を回収できる場合のみ互換層の研究を再検討する。現状の主要演算がGEMM・Attention・量子化decodeに集中する用途では、少数のVulkan kernelへ設計を移す方が合理的と判断する。互換化そのものがGPU命令性能を上げるわけではない。

## 5. 生成AI演算ごとの改善層

| 用途・演算 | 第一に改良する層 | 仕様案 | ドライバー／命令側の役割 |
| --- | --- | --- | --- |
| WAI UNet／Transformer GEMM・conv | GPU kernel＋アプリ | 実M/N/K・strideを収集、tile・im2col再利用・vector load。次元固定の限定dispatch | ACO出力のspill・F16変換・loadを検査。PS5 capabilityは維持 |
| MOSS FFN Q4 up/down | GPU kernel | 現行GEMM単位predecodeを対照に、tile内load再利用・LDS配置・F32累積・正確なepilogue融合を追加比較 | 高速INT8 dotを前提にしない。Q4を全量dense化しない |
| Attention | GPU kernel＋graph | 最新限定shared-KV経路を対照にhead128等のtile・layout/copy・split-Kを追加比較。softmax安定性維持 | subgroup・LDS・occupancy。既採用の対象限定LDS制限除去を新提案に再計上しない |
| FP16混合精度 | shader＋数値方針 | storage/input F16、accumulatorとsoftmax等をF32。precisionを演算ごとに指定 | packed mathが出るかISA確認。BF16/WMMAの有効化で代用しない |
| LoRA | アプリ＋kernel | 独立q/k/vとrank/scaleを保持、ADD/packの既存融合を維持、GEMM epilogue拡張を検討 | 融合でVGPRやreadが増えれば撤退。runtime adapter変更をcache keyへ |
| ControlNet | graph＋kernel | 実装済CFG batchingを維持、shapeごとのworkspace共有、重み再転送を計測して削減 | driverのみで条件分岐やgraphを理解させない |
| 重み・activation再利用 | アプリ／GGML allocator | immutable／scratch領域分離、size class、事前確保、最大連続空き監視、完了後recycle | VA窓・alignment・cache/fenceの契約維持 |
| CPU CLIP／Qwen | アプリ＋backend | coldとcache missを対象に段階的offload、VRAMとの交換条件を評価 | WAI warm CLIP0秒、LLM decodeとは別目的。容量不足ならCPU維持 |
| LLM Q4等の量子化GEMM | GGML Vulkan kernel | prefillは大M GEMM、decodeは小M matvec別経路。解凍＋積和融合、read coalescing | dot acceleration queryを守る。tensor core前提を外す |
| LLM KV cache | アプリ＋Attention kernel | K/Vの型、layout、context、GQA、appendの局所性を固定。量子化KVは品質別試験 | barrierとaliasing、long contextでの帯域／容量を評価 |
| Prefill／Decode制御 | アプリ＋graph | batch/ubatch、command再利用、tokenごとのCPU同期・readbackを最小化 | 必須完了待ちは残し、GPU未完了のlogitsやKVを読まない |
| 将来の複数PS5 | scheduler＋通信 | 最初は独立request分散、同一モデルを各機に常駐。token単位モデル分割は別研究 | 複数機のGDDRを一つのVkDeviceのメモリとして扱わない |

多機化では単一LLMのtensor parallelより独立requestのthroughput向上を先に測る。モデル分割は層ごとの転送量、実ネット帯域、往復latency、同期回数に制約され、概算通信下限 `Tcomm >= bytes/Bnet + messages*latency` が演算削減を上回れば採用しない。PS5間高速GPU interconnectを仮定しない。

## 6. 改善優先順位・採否条件

以下の期待効果は測定済み倍率ではない。「条件付き」は7章の式で見積もり、実験後に更新する。高／中／低は現コードを起点とする相対評価。

| 優先・候補 | 改善対象 | 実現可能性／難易度 | 期待する効果と根拠 | 主なリスク | 検証方法 | 採用条件／撤退条件 |
| --- | --- | --- | --- | --- | --- | --- |
| P0 来歴・timestamp・形状profile | アプリ／計測 | 高／低～中 | 最新kernel15の比率を再確定し誤認を減らす。計測自体は高速化と数えない | query負担・scope重複 | B0/B3/B4、計測OFF比較 | 有効結果100%、追加submit/wait0、end-to-end負担1%以内を目標。満たせなければ粗粒度化 |
| P1 FFN/Q4 GEMM追加特化 | GPU kernel／ACO確認 | 高／高 | 前段サンプルFFN40.15%。対象20%短縮なら前段区間内約8.03%短縮という仮定計算。最新寄与は再profileが必要 | 精度、VGPR/LDS、tail | B1実形状＋B5、既存predecodeを対照 | kernel中央値5%以上・全体3%以上を目標、数値gate維持。再現差なし／品質失敗なら旧kernel |
| P1 Attention tile追加調整 | GPU kernel | 中～高／高 | 前段サンプル25.41%。対象20%短縮なら前段区間内約5.08%短縮。最新shared-KVでの率は未知 | softmax精度、LDS競合、長系列 | B1/B5/B6、head/length別、既存調整版を対照 | 同上。256だけ速い候補、p95悪化5%超は対象限定または撤退 |
| P1 workspace・断片化削減 | アプリ／GGML | 高／中 | 実際の連続領域不足に対処。allocation失敗回避が主目的、速度値は未推定 | 寿命・alias・予約圧迫 | B7、サイズ往復・adapter切替 | 最大連続空きが実要求＋既定余裕以上、残量リーク0。常駐増でOOMなら旧配置 |
| P2 exact epilogue・copy融合 | GPU kernel／graph | 中／中～高 | dispatchとread/write削減。MOSSの既存6.62%は追加効果に再計上しない | 演算順・LoRA分岐・register増 | B1/B3/B5、独立q/k/v | exact系は既存gate＋PNG一致。全体3%未満でもメモリ改善目的なら別採否 |
| P2 F16 storage＋F32累積 | kernel／アプリ | 中／中 | 帯域・容量節約。既存MOSSのF16累積失敗から全FP16化は除外 | 変換費・精度・初回cache | B1/B5/B8 | 既存閾値を緩めず成功。F16 LoRAの既存遅化を上回る根拠なければ速度策として撤退 |
| P2 persistent pipeline cache | アプリ／driver cache | 中／中 | coldにcompileがある場合のみ削減可能。warm効果は未確認 | stale/破損cache・I/O | B0/B3、compile時間・hit数 | cold中央値5%以上を目標、warm悪化なし。compileが微小なら保留 |
| P2 LLM prefill/decode分離 | GGML kernel／アプリ | 中／高 | 大GEMMと帯域型matvecを別最適化。当環境の基準値は未測定 | offload漏れ・KV精度 | B6/B8、同GGUF・context | pp/tgを別に5%以上目標、他方p95悪化5%超は形状限定。品質悪化なら撤退 |
| P3 CPU encoder段階offload | アプリ | 中／高 | cold／prompt変更時のCPU時間のみ対象。warm CLIP0秒には効果なし | GPU pool圧迫・モデル切替 | B5 cold/cache miss＋B7 | 全体改善と容量gate両立。warmだけを根拠に採用しない |
| P3 ACO/NIR pin更新・局所修正 | compiler／driver | 中／高 | ISAに具体的なspill等を見つけた場合。更新だけの効果は未推定 | 命令差分・ABI・広範な回帰 | B1～B8、同shaderで旧新比較 | 対象5%かつ全体3%目標、PS5回避策維持。新fault／数値失敗ならarchiveごと戻す |
| P3 submit/待機policy改善 | driver／runtime | 中／高 | idle gapが確認された時だけ。MOSS DiT submit測定区間は約34ms | busy spin、timeout、解放競合 | B3/B4、CPU時間とidle gap | 実クリティカルパス短縮を確認。wait wallを根拠にbarrier削除しない |
| P4 AGC限定kernel比較 | GPU制御／compiler | 未確認／高 | dispatch CPU負担が支配的なら候補。同じISAの演算速度向上は未保証 | metadata、同期、資源所有権 | 8章の同一kernel比較 | 全体5%以上かつ維持費に見合うことを目標。GPU同等・CPU差微小ならRADV維持 |
| P4 真の非同期Compute | driver／OS基盤 | 未確認／高 | 独立workと空き資源がある場合だけoverlap余地 | hang、cache競合、障害復旧 | 公開queue制御の証明後B4/B8 | 依存と所有権を説明できなければ着手しない。単ringより遅ければ撤退 |
| 保留 ROCm/HIP全移植 | runtime／driver／compiler | 低／非常に高 | 再利用資産は増える可能性。PS5性能の根拠なし | KFD/HSA/ABI不在・開発費 | 単一kernelとruntime最小機能の別研究 | 必要APIと費用上限を先に確定。限定Vulkan移植で目的達成なら終了 |
| 保留 CUDA全面互換 | runtime／compiler／library | 低／非常に高 | 資産移植が主目的。演算高速化の直接策にはならない | API互換・ライセンス・維持費 | API棚卸し・代表kernel限定試験 | 大量資産を再利用できる定量根拠がなければ採用しない |

各数値は**提案する採用目標**であり達成予測ではない。誤差より小さい差は「差なし」とする。性能向上がなくてもOOM解消など別目的で採る場合は、その目的と速度の費用を別途記録する。

## 7. 改善効果の見積もり方

### 7.1 理論性能と実効性能

公称FP32上限は約10.3TFLOPS。変動クロック、メモリ共有、命令mix、占有率、依存で低下する。F16 storageを使うだけで上限を2倍にしたり、INT8 TOPSへ換算したりしない。GEMMの有効演算は `F=2*M*N*K`（FMAを2 FLOP）とし、Q4 unpack／scale／softmaxは別の処理量を記録する。

`Peffective = F / GPU_seconds`、`Blogical = logical_read_write_bytes / GPU_seconds` とする。FLOP数が確定していない画像生成全体からTFLOPSを逆算しない。実際のDRAM bytesを取れないときは「論理帯域」と表記し、cache hitによる448GB/s超の見掛け値を実DRAM帯域にしない。

Rooflineの参考式は `P <= min(Pcompute, Bmeasured * arithmetic_intensity)`。現時点ではBmeasuredや全演算量が不足し、WAIの理論比効率やGPU使用率は**算出不可**。必要な入力をB1/B2/B4で取得する。

### 7.2 条件付き計算

排他的なクリティカルパス割合f、対象の速度倍率sが測れた場合だけ、`Tnew = T0*((1-f)+f/s) + added_overhead` を使う。例えば**仮定として**117.6秒の25%を2倍速にでき、追加費用0なら102.9秒（12.5%短縮）。f=25%はWAIで測った値ではなく、この値をロードマップの約束にしない。

MOSSのsampled区間では、FFN時間を20%減らせる仮定なら `19.831548 - 7.962438*0.20 = 18.2390604秒`。Attentionの20%短縮なら18.8236216秒。どちらも**2 forwardの測定区間に限定した感度分析**で、47.76秒の全生成やWAIの117.6秒へ同じ率を掛けない。複数候補は相互作用があるため短縮率を足さない。

メモリ上限は公称16GBよりアプリ実予約・予算を優先する。WAI9422MiB／予算8.75GiBと、MOSS予約10GiB／推論9.5GiB／pool外reserve1GiBは別構成。後者の値をWAIへ無断適用しない。重みW要素の一括F16展開だけで最低2W bytes必要になり、元Q4・activation・adapter・workspaceが加算される。9.5GiBを重みだけに使っても上限は約51億要素で、実際にはさらに小さい。全面predecodeを容量確認なしに採用せず、既存のGEMM単位scratch方式を対照に限定cacheを比較する。

LLM decodeの粗い下限は `Ttoken >= bytes_actually_read_per_token / Bmeasured`。全重みをtokenごとに読む仮定なら重み＋KV転送が支配し得るが、GQA・cache・batch・実読出量によって変わる。448GB/sを実帯域としてtokens/sを約束しない。

## 8. ベンチマーク仕様

**ここに記す実行は将来計画であり、今回は一つも実施しない。** 自動CI・console自動巡回・自動再試行は作らない。所有者がMOSS完了を確認した後、既存アプリの安全な通常終了と復帰手順に従って、範囲を限定して評価する。

### 8.1 B0：再現manifestとcache条件

各結果へ、hardware型、firmware、SELF/archive SHA256、ソースcommit＋差分hash、SDK/toolchain版、Mesa/ACO pin、shader/SPIR-V hash、driver/device/cache UUID、queue/capability dump、メモリ予約／予算、精度mode、モデル/tokenizer/LoRA/VAE/controlのhash、入力fixture hash、sampler/sigmas/seed、steps/CFG、batch/ubatch/context、backend/fallbackを保存する。private入力は本文をcommitせずfixture IDとhashを記録する。

cache軸は独立管理する：C1 app/model未読込、C2 同一プロセスmodel読込済み＋conditioning miss、C3 同一設定conditioning hit、C4 process再起動＋persistent shader/pipeline cache hit、C5 実験専用cache miss。OS disk cacheをflushできなければ「OS cache未統制」と明記し、完全coldとは呼ばない。既存cacheを削除せず実験namespaceを分ける。

warm-up後、A/B順序を交互に最低3組、比較用warm有効サンプルを各5以上、app-coldは各3以上を目標とする。中央値、範囲、p95、平均、標準偏差、生データ、除外理由を保存する。少数nのp95は安定した母集団推定ではないと明記する。既存MOSSの「プロセス最大4試行」等の制約を緩めず、必要な通常再起動を挟む。温度・clockを取れない場合は交互順序・休止条件・run順を残し、不確実性として扱う。

### 8.2 測定群

| ID・測定対象 | 入力・条件 | 出力・比較方法 |
| --- | --- | --- |
| B1 FP32/F16/INT8/Q4行列積 | 正方256/512/1024/2048と実profileのM/N/K、LLM M=1/32/512。K3072/8192、Attention head64/128等は実モデルと照合。tile tail・stride・transposeを含む | GPU ns、2MNK/GPU時間、dtype/acc別、ISA、VGPR/LDS/spill。INT8 APIが実行できてもdot加速なしならその事実を記す。BF16/cooperative非提供はN/A |
| B2 メモリ帯域・転送 | fill/read/copy/triad、1MiB/16MiB/256MiB/512MiB、pool余裕内でcacheを超えるworking set。CPU→GPU準備、GPU→CPU確認、flushを個別測定 | copyはread＋writeの2B/t、triadは定義した3B/t。論理帯域とCPU memcpy時間、mapping/cache費用。UMAなのでPCIe帯域とは表記しない |
| B3 dispatch・compile・同期 | empty/最小kernel、反復1/10/100/1000、同一command内batchと複数submit、compile/cache miss/hitを分離 | CPU記録/submit/待機、GPU dispatch区間、ns/dispatch、pipeline compile件数。空kernelの差を大kernelへそのまま外挿しない |
| B4 CPUとGPUの時間 | graph→command→submit→GPU→fence→readbackの相関ID。重み読込、allocation、compile、host演算を分離 | 排他的CPU区間・包括scopeを明示。GPU区間の和、経過span、idle gapを別値にし、wait wallをCPU overheadとしない |
| B5 画像生成全体 | WAI V16参照は3.1条件。現行WAIは別基準ID。MOSSは4 steps/専用sigmas/rank144等を独立fixtureにする | native generationとAPI所要時間を別計測。cold/warm、step数、各工程、fallback、PNG/finite検査。256はsmoke、1024が主評価 |
| B6 LLM Prefill/Decode | 採用commit/GGUF/tokenizer確定後、固定prompt tokens128/512/2048、decode128 tokens、context512/2048/8192は容量内のみ。batch/ubatch、KV型、GQA、offload層数固定 | prefill tokens/実prefill秒、decode tokens/逐次decode秒、TTFTとtoken latency p50/p95を別表示。prompt/tokenization/load/sample/network含否を明示 |
| B7 容量・断片化 | 256→1024→256、LoRA/control有無と切替、context伸長、OOM境界は既存予算内で限定 | reserved/owned/live/peak、CPU借用、最大連続空き、allocation回数/失敗、GPU完了後残量。RSSとGPU-labelled重複分を加算しない |
| B8 数値・品質・安定性 | kernel fixture→既存全数値gate→固定画像／LLM corpus→連続試験の順 | 下記品質gate、fault/NaN/Inf/timeout0、資源返却、出力取得一致。エラーを速い実行として集計しない |

LLMのpp/tgを分ける設計は[llama-bench公式説明](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md)に合わせる。ただしベンチ結果の比較には固定commitの実引数を添え、PS5向け実行可否は事前のhost確認と後日の実機gateで判定する。

### 8.3 GPU timestampの信頼性と誤差

1. 起動ごとに対象queueのtimestampValidBits、physical deviceのtimestampPeriod、query対応を取得する。既存MOSSの64bit/10nsを固定値として埋め込まない。10nsは単位であって測定精度の保証ではない。
2. 同じqueueの順序付けされた区間を測る。開始は前のworkを含めない境界、終了は対象computeの完了を保証するstageとbarrierを使う。compute stage同士のtimestampだけで前後dispatchの重なりを排除したとみなさず、採用するVulkan timestamp規則を固定する。
3. 既存完了fence後にavailabilityを確認して読み戻す。hot pathへquery取得の追加WAIT・submit・queue idleを入れない。query reset/reuseは完了と寿命を守る。必要なhost cache操作も記録する。
4. 差分はvalidBitsの幅でwrapを処理し、0bit／availabilityなし／順序異常／overflowは無効結果として除外理由を残す。異なるqueueやCPU clockと直接引き算しない。calibrated timestampが実際に使えなければCPU/GPUの絶対時刻整列は行わない。
5. empty query、既知の短・長kernel反復、計測ON/OFFを比較する。GPU spanとCPU完了時間の範囲整合を確認し、計測負担を報告する。noiseより小さい差を改善と扱わない。
6. 親graphとshader分類は同じdispatchの別集計。scope IDとparent IDを保存し、包括scopeを合算しない。timestampだけではCU busy率・DRAM counter・実クロックは測れない。

仕様の根拠は[Khronos Queries](https://docs.vulkan.org/spec/latest/chapters/queries.html)。当環境の精度検証はまだ追加していない。

### 8.4 数値・品質と長期安定性の採用gate

精度を維持する融合・配置変更は、元GPU kernelとのtensor比較、既存数値gateの全成功、固定fixtureのPNG全バイト一致を基本とする。演算順を変える場合はmax abs/relative、RMSE、非有限値を記録し、既存許容値を緩めて成功にしない。MOSS最新記録のQ4基準はabs0.001＋rel0.01、追加融合／Attentionはabs2e-5＋rel2e-5である。小行列はCPU高精度参照も使うが、CPU参照成功だけでPS5成功とはしない。既存kernel15の旧版との画素差は3.2の限定実績として記録し、今後の品質基準を既に満たしたとは主張しない。

混合精度や量子化KVは別の品質変更として管理する。提案する追加最低基準は、固定画像集合でSSIM>=0.99・LPIPS<=0.01、目視で意味／構図／ControlNet追従の劣化なし、LLM固定corpusのperplexity相対悪化1%以内・logits誤差とtop-k一致率を併記、とする。これらの閾値は**未校正の暫定値**であり、既存gateより緩い場合は既存gateを優先する。指標だけで意味品質を保証せず、品質許容を変える採用は別途明示する。

安定性はまず限定fixture、次に通常終了を挟む繰返し、将来の承認された連続試験へ広げる。最終目標は同条件100要求または2時間以上でfault/timeout/nonfinite0、終了後owned残量の単調増加0、最大連続空きの継続悪化なし。MOSSの現制限を解除して今これを実行しない。失敗時に自動再送・強制kill・曖昧なGPU資源の手動解放を行わず、既存の停止・通常復帰手順へ戻す。

### 8.5 RADV対AGCの公平な比較

同一compiler pin・shader hash・数値精度・入出力配置・work量・clock/cache条件を固定し、まず一つのGEMMで①CPU記録/submit、②GPU時間、③同期/readback、④結果誤差を比較する。機械語が異なる場合は「API差」ではなくcompiler/kernel差も含むと明示する。AGC側も同じcache/fence保証を実装し、保証を省いた速い経路とは比較しない。

同じ命令のGPU時間が変わらずCPU差だけなら、そのクリティカルパス寄与を全生成へ戻して評価する。ネイティブ経路に必要なshader metadataや同期契約を公開情報だけで確定できなければ、比較は未実施のまま終了する。

## 9. 推奨アーキテクチャ

共通のGGML graph／tensor管理とRADVを標準backendとして保持し、**能力＋形状＋dtype＋adapter条件で選ぶPS5専用kernel registry**を追加する将来設計を推奨する。未知形状・未対応精度は既存kernelへ戻す。PS5名だけで新経路を選ばず、実際のextension/propertyとビルドmanifestを照合する。

registryの各候補はdefault OFF、独立した数値gate、速度／容量実績、対応形状、archive/SELF hash、fallback理由を持つ。融合は一演算群ずつ、量子化方式や推論stepsの変更は別実験とする。既存API・モデル形式・ControlNet/LoRA機能・CPU fallback条件を保つ。既存機能を削って速くする案は同一品質比較から除く。

ドライバーの責務は正しい命令能力・VA・submit・同期・cache管理、コンパイラは命令生成、AI kernelは数式とデータ再利用、アプリはgraphと寿命とモデル条件に分ける。**GEMM/Attentionの計算再利用、LoRA融合、KV layoutのような演算知識が必要な改善は、ドライバーを改造するよりAI kernel／graphで行う方が合理的**である。

AGCは必要性が定量化された時だけ限定backendとして追加する候補に留める。ROCm/HIP／CUDA互換は現在の標準経路に組み込まない。

## 10. 実装ロードマップ・成功基準・ロールバック

本章は後日の作業案であり、今回の実装許可やMOSS完了確認の代わりにはならない。全段階でGitHub Actions／その他CIは禁止を継続し、所有者の指示変更がなければhostの手動確認だけを用いる。

| 段階 | 作業・開始条件 | 成功基準 | 中止・ロールバック |
| --- | --- | --- | --- |
| 0 今回 | 読取調査、仕様、private downstreamと証拠要約。console操作なし | 出典と分類、117.6秒条件、未確認項目、採否条件が揃う。Actions無効・run0確認 | doc差分だけ戻せる。driver／既存SELFは変更しない |
| 1 後日のhost準備 | 実装再開の指示後、manifest・profile設計・shape抽出・限定kernel prototype | compile/静的検査・host数値参照成功、既定経路OFF、旧成果物保持 | コンパイル失敗やABI差でprototypeを撤回。host成功をconsole成功としない |
| 2 基準の再確定 | **所有者がMOSS Image完了を確認**してから、通常手順で限定実機測定 | B0～B8の基準、WAI現行版とV16系列、LLM採用版を区別。timestampの有効性確認 | 新fault・メモリ異常なら実験を止め、元SELF/config/archiveへ通常復帰 |
| 3 kernel優先 | GEMM→Attention→exact融合→allocatorを一つずつ比較 | 6章の改善率目標、既存精度gate、容量、p95、出力品質を満たす | 形状ごとのswitchをOFF。精度失敗、noise内の差、OOMは旧kernelへ |
| 4 compiler/driver限定 | ISA上の具体的問題、compile/submit/idle負担が確認された場合 | 同shader対照で改善と非回帰を確認。PS5命令回避策を維持 | pin・SDK・archive・SELFを一組で戻す。cache namespaceも旧版へ |
| 5 AGC比較 | 公開情報だけでmetadata／同期契約と資源所有権を説明できる場合 | 一kernelの正しさと全体寄与を確認、全体5%目標と維持費を評価 | 利益微小／契約不明なら移行終了。RADVを継続 |
| 6 LLM／多機 | 単機のpp/tg・KV品質基準を確定後 | shape別pp/tg、long context、独立requestのthroughputを定量化 | model shardingの通信費が利益を上回れば独立request方式へ |
| 研究保留 | ROCm/HIP全移植・CUDA全面互換・別compute queue | API/OS依存表、費用上限、限定実証の採否を別仕様化できること | 目的を既存Vulkanで達成できれば着手しない／中断 |

切戻しは単にgit revertするだけでなく、以前の検証済みSELF、RADV archive、設定、shader、数値mode、cache namespaceを対応付けて保存する。通常のジョブ完了・idle・OS終了を確認して復帰し、firmware更新・システム領域変更・既存モデル破壊を伴わない方式にする。今回はその切替自体も実施しない。

## 11. 出典と未解決事項

### 調査したローカル資料

| 資料ID | 読取対象（各元プロジェクトからの相対パス） | 用途 |
| --- | --- | --- |
| W1 | WAI `docs/optimization-20261019.md` / `optimization-20261019-evidence.json` | 117.599516秒と13成功記録、条件、PNG |
| W2 | WAI `docs/unet-profile-logsync-20261019.md` | CPU wallの限界、既修正fsync、断片化 |
| W3 | WAI `docs/radv-build.md` / `dependencies.lock.json` | Mesa/SDK/host toolchain来歴 |
| W4 | WAI `docs/feature-classification-20261019.md` | V18の別条件記録と適用範囲 |
| M1 | MOSS `docs/moss-dit-gpu-profile-20261021.md/.json` | GPU profileとquery条件、CPU submit |
| M2 | MOSS `docs/moss-dit-fusion-20261020.md` | 既実装の融合、6.62%、精度・メモリの限界 |
| M3 | MOSS `docs/moss-turbo-memory-options-20261020.md` | chunk/F16 storageの棄却・交換条件 |
| M4 | MOSS `docs/moss-dit-kernels-20261021.md/.json` / `docs/status.md` | 読取時点の追加kernel基準、2観測平均、画像差、＋96MiB |
| M5 | MOSS `docs/moss-mixed-precision-20261020.md` / `moss-performance-optimization-20261020.md` | FP16候補の拒否とF32累積による修正 |
| W5 | WAI `docs/moss-performance-mixed-20261020.txt` / `moss-operator-optimization-20261020.txt` | 旧精度・tile比較。現Turbo4への外挿禁止 |
| W6 | WAI `docs/PS5LM-comparison-20261018.txt` | 公開LLMと画像生成の条件差 |
| C1 | Mesa winsys / physical device、WAI V16 backend、MOSS overlay | API広告・実装・未測定候補の区別 |

これらは今回の読取時点のsnapshotであり、他作業で更新され得る。主要な元文書hashと抽出内容を[証拠JSON](evidence/ps5-ai-gpu-research-20261021.json)に固定する。元ログの再配布や公開を前提にせず、private fixtureは所有者の環境で管理する。

### 公開一次資料の補足

上記本文のリンクに加えて、[llama.cppのVulkan build](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md)は一般的なbackendの出典であり、PS5の動作保証ではない。[AMD ROCm向けWindows driver release](https://www.amd.com/en/resources/support-articles/release-notes/RN-RAD-ROCM-10-01.html)はPC向け配布で、PS5へ適用する仕様ではない。OSSを取り込む場合は各ファイルのlicense・NOTICEを保持し、AGCの非公開SDK・権利上利用できないshader/compilerコード・実機抽出moduleを依存や成果物に含めない。

未解決の必須項目は、①現行SELFと全source差分の完全対応、②WAI全演算のGPU profile、③実帯域・実クロック／busy率取得可否、④配備LLMとpp/tg/KVの基準、⑤AGC compute metadata／相互運用の公開契約、⑥長時間・任意入力の安定性である。確認できるまで「未確認」を維持する。

## 所有者の開発再開指示後の追記

所有者がPS5側の完了と開発・実機検証を明示的に許可し、対象をMOSS/LLM共通の
Vulkanドライバー高速化へ限定した。本文の「今回実装しない／実機を使わない」は
調査段階の記録であり、現在の実験段階は `AGENTS.md` の再開指示に従う。
CI/GitHub Actions禁止は維持する。

最初にモデルやGGMLを含まない最小Vulkanプログラムを作成した。
[計測branch](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-profile)で
未変更RADVの3ケース・111回の整数readbackとfence完了を確認した。
[同期実験branch](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-submit-wait)では
完了確認済みqueueのmarker cache操作を省く1要因だけを変更し、同じ最小プログラムで比較した。

完了済みfence照会のhot loopは1回換算約350→32 ns（31ブロック中央値）を観測した。
dispatch全体では初回に明確な差がなく、追加比較も約1～4%の差に留まる。
各armの独立起動数が不足しており、推論高速化や長時間安定性は未確認。
候補は実験branchのみで既定OFF、元のMOSS SELFと通常サービスは復元・動作確認済み。
WAIの117.600秒やMOSSの生成時間を、このdriverの改善率へ外挿していない。
詳細な条件、全summary、hash、採否条件、再現手順は同期実験branchの
`docs/experiments/submit-wait/idle-marker-20261021.md` に記録した。
