# 改善別ブランチと独立検証

> Current driver qualification: `fix/ps5-completion-snapshot` separates a
> correctness fix from the opt-in speed path in
> `experiment/ai-submit-wait-qualification`. This starts a new comparison
> series with the fix on both sides. See the
> [measured qualification record](submit-wait-qualification.md). Original
> planned branches and their creation baseline remain historical; do not mark
> their unimplemented work as tested. The owner authorized minimum-program
> console validation and application regression; CI remains prohibited.

各改善を同じ固定基準から分岐し、他の改善を混ぜずに比較するための入口。
初期段階では計画・結果テンプレート・記録確認ツールを準備した。
所有者はその後PS5側の完了を確認して開発・実機検証を許可し、現在はMOSS/LLM共通の
Vulkanドライバー高速化へ対象を限定した。アプリ専用FFNの変更は採用しない。
最小probeと対照は `experiment/ai-profile`、最初のdriver変更は
`experiment/ai-submit-wait`。各branchの実測記録を参照し、他の計画を実装済みとしない。
元の仕様は[GPU最適化仕様](../ps5_ai_gpu_optimization_spec.md)。

## 基準とブランチ

- 共通基準tag：`ai-gpu-experiments-v1`。force更新・削除をしない。
- 各 `experiment/ai-*` はこのtagの同じcommitから直接分岐する。他の改善ブランチを親にしない。
- 最小測定基盤の共通commitだけを各実装branchへ取り込める。別の高速化要因は混ぜない。
- [catalog.json](catalog.json)に改善ID、ブランチ、対象、試験群、採否条件を定義する。
- mainの `branches.json` に固定基準commitと作成時の各branch tipを記録する。以後tipが進んでも作成時の記録は上書きしない。
- mainは比較基準と一覧を管理する。個々の実験は対応するbranchだけへcommitする。
- 既存のMOSS kernel15などを再実装・再測定済みと主張しない。新たな変更の寄与だけを比較する。

ブランチ名の一覧は次のローカルコマンドでも確認できる。

```powershell
python tools/ai_experiment.py list
git branch --list 'experiment/ai-*'
```

Pythonは利用可能なPython 3実行ファイルを使用する。追加packageは不要。
共通記録checkerの手動host検査は `python tests/test_ai_experiment.py`。
試験データは合成値で、PS5の性能結果として扱わない。

## 各ブランチでの確認

例：FFNの計画を確認する。以下のコマンドはPS5にもネットワークにも接続しない。

```powershell
git switch experiment/ai-ffn-q4-gemm
python tools/ai_experiment.py check ffn-q4-gemm
git diff ai-gpu-experiments-v1...HEAD --stat
```

そのブランチの `docs/experiments/<ID>/` に次の3ファイルがある。

| ファイル | 用途 |
| --- | --- |
| `plan.json` | 基準commit、変更する要因、対象層、前提、試験群、採否、禁止事項 |
| `verification.md` | その改善だけの対照設定・実験設定・試験順・復旧方法 |
| `result.template.json` | 未測定の結果枠。時刻は空配列、判定はnull。仮の速度値を入れない |

`check` の成功は計画ファイルの整合性だけを示す。性能・機能・実機安全性の証明ではない。
upstreamのactive文書にはconsole作業があるが、この依頼の作業対象とは異なるため実行しない。

## 独立比較の手順

1. 所有者の再開許可に基づき、まずモデル非依存の最小Vulkanで対照を検証する。GPUタイトルを重ねず、実際のnative所有者を照合する。CIは禁止。
2. 各branchの前提を満たし、driverの一要因だけを変更する。ROCm/CUDA互換等のresearch-only branchは実行基盤の成立から別判定する。
3. WAI/MOSS/LLMは別のsource projectである。このリポジトリだけで実モデルを実行できるとはしない。対象source commit＋差分hash、binary/model/fixtureのhashを実験ごとに固定する。
4. 同一の対象アプリsourceからA＝追加改善OFF、B＝その改善のみONを構築する。他の採用済みkernelや設定は固定する。基準tagのprobeをWAI/MOSSの配備binaryと取り違えない。
5. controlの改善OFF状態を毎回同じ既存成果物で確認する。branchに追加した改善を「対照にもON」にしない。途中でmain更新や別branchを取り込む場合は新しい比較系列にする。
6. B0～B8のうちplanで指定したものを行い、cache状態ごとに結果を分ける。WAI117.600秒は歴史的n=1の参照値で、新しい反復比較の対照サンプルには混ぜない。
7. 今後の測定後、テンプレートを `.local/ai-experiments/<ID>/result.json` 等へコピーし、元証拠をローカルで保持する。個人の保存先・接続先・token・raw log・binary・modelはcommitしない。
8. 同一cache層で各arm最低5サンプルを揃えて `compare` に渡す。独立起動数が不足する段階は未採用の探索として記録する。MOSSの制限は実際の配備版の契約を維持し、古い試験版の4試行制限を現行serviceへ戻さない。
9. 数値・画質・容量・安定性と計測誤差を人がレビューする。遅化・品質失敗・所有権異常ならswitchをOFFにし、以前の検証済みartifactへ通常手順で戻す。

将来の記録の形式を確認し、中央値を比較するだけのコマンド：

```powershell
python tools/ai_experiment.py compare .local/ai-experiments/ffn-q4-gemm/result.json
```

`compare` は外部プログラムを起動せず、ネットワークを使わず、記録を読むだけ。
未測定テンプレートには `not_run` を返す。測定済みでは、不足条件、別fixture/cache、非正値・非有限の時間、未確認gate、基準commit不一致を拒否する。
精度変更branchだけは宣言したprecision差を許すが、その場合も同一品質を自動認定しない。
driver/compiler・shaderの版差は各armのartifact hashと外部manifestで追跡し、共通条件に混ぜて不一致を隠さない。

`settings` はworkload別に全設定を記録する。画像ならwidth/height/steps/CFG/sampler/sigmas/seed/LoRA/ControlNet、LLMならprompt/generated/context tokens・batch/ubatch・offload層・KV型・tokenizerを含める。
小行列ならM/N/K/layout/stride、メモリならサイズとread/write算定、dispatchなら反復数とsubmit単位を記録する。
`model_sha256` はモデルを使わないmicrobenchでは固定生成器／shape manifestのhashにし、その旨をsettingsへ書く。
同じrecordは一つのworkload・cache層・主指標だけを扱う。kernel時間と画像全体時間、prefillとdecodeを混ぜない。

## CIと実機の禁止を維持

GitHub Actionsはリポジトリ設定で無効のままとし、workflow dispatchや他のCIも起動しない。
`make ci` は実行しない。手動のローカル記録確認だけを用いる。
The original research phase prohibited console operations. The owner's later
authorization permits the scoped native Vulkan qualification and regression
work described above; it does not implement or qualify all planned branches.
CI/GitHub Actions remains disabled and must never be started.

各branchを共通tagへ戻す必要はなく、未採用のbranchをmainへmergeしないことで分離を維持できる。
複数改善の併用は単独採否後の専用integration branchで改めて計測し、単独の短縮率を足さない。

## ブランチ一覧

| 優先 | 改善 | 独立ブランチ |
| --- | --- | --- |
| P0 | 計測・形状profile | [experiment/ai-profile](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-profile) |
| P1 | FFN Q4行列積 | [experiment/ai-ffn-q4-gemm](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-ffn-q4-gemm) |
| P1 | Attention tile調整 | [experiment/ai-attention-tiles](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-attention-tiles) |
| P1 | workspace・断片化 | [experiment/ai-memory-pool](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-memory-pool) |
| P2 | epilogue・copy融合 | [experiment/ai-epilogue-fusion](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-epilogue-fusion) |
| P2 | FP16データ・FP32累積 | [experiment/ai-fp16-fp32-acc](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-fp16-fp32-acc) |
| P2 | 永続pipeline cache | [experiment/ai-pipeline-cache](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-pipeline-cache) |
| P2 | LLM Prefill | [experiment/ai-llm-prefill](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-llm-prefill) |
| P2 | LLM Decode | [experiment/ai-llm-decode](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-llm-decode) |
| P2 | KV cache配置・append | [experiment/ai-kv-cache](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-kv-cache) |
| P3 | CPU encoder段階offload | [experiment/ai-cpu-encoder](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-cpu-encoder) |
| P3 | ACO・NIR局所改善 | [experiment/ai-aco-nir](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-aco-nir) |
| P3 | submit・待機policy | [experiment/ai-submit-wait](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-submit-wait) |
| P4 | AGC限定Compute比較 | [experiment/ai-agc-compute](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-agc-compute) |
| P4 | 真の非同期Compute | [experiment/ai-async-compute](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-async-compute) |
| P4 | 複数PS5のrequest分散 | [experiment/ai-multi-ps5](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-multi-ps5) |
| 保留 | ROCm/HIP実行基盤調査 | [experiment/ai-rocm-hip](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-rocm-hip) |
| 保留 | CUDA互換・HIPIFY調査 | [experiment/ai-cuda-compat](https://github.com/akiba-tokyo-jp/PS5-Vulkan-Inference/tree/experiment/ai-cuda-compat) |
