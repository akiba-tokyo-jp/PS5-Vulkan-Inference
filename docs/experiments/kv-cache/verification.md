# KV cache配置・append：独立検証計画

- branch：`experiment/ai-kv-cache`
- 共通基準：`ai-gpu-experiments-v1` / `3054eb1061a9e81af6e65a8703e17b2c4f8f4b23`
- 目的の層：アプリ／Attention kernel、対象source project：LLM
- 状態：**計画のみ・今回の演算実装なし・実機未検証・CI禁止**

[共通手順](../README.md)と[全体仕様](../../ps5_ai_gpu_optimization_spec.md)を適用する。

## 一度に変更する要因

KV layoutまたはappend方式だけ、KV型は固定。別の改善branchをmergeして寄与を混ぜない。

| 対照A | 実験B |
| --- | --- |
| 同じcontext/GQA/KV型の既存cache | 同精度で連続性・局所性を改善。量子化KVは別系列 |

## 前提

採用LLMのcommit/GGUF/tokenizer/offload/KV型と単機pp/tg基準を先に確定する。

所有者によるMOSS Image完了の確認と実装再開の指示が揃うまで、PS5へ接続・配置・起動・停止・生成・ログ取得をしない。
当repositoryのtagはprobeと仕様のGit基準であり、対象アプリの配備SELFを意味しない。
実装は対象projectで同一control sourceを固定し、追加改善OFF/ONだけで比較する。
model/fixture、採用済kernel、精度、予算、sampler/steps/seed、LLM設定を記録する。

## ローカルで今できる確認

```powershell
git switch experiment/ai-kv-cache
python tools/ai_experiment.py check kv-cache
python tools/ai_experiment.py compare docs/experiments/kv-cache/result.template.json
git diff ai-gpu-experiments-v1...HEAD --stat
```

上の成功は計画と未測定テンプレートの整合性だけを示す。時間短縮やGPU実行の証明ではない。

## 後日の検証順

1. `plan.json` のapplication source/diff、artifact/model/input hashとB0の全条件を揃える。不足時は未確認のまま停止する。
2. 対照Aだけで数値・有限値・容量・完了fence・出力取得を確認する。現在あるMOSSの限定試行数やadmissionを緩めない。
3. 試験群 **B2 / B6 / B7 / B8** を実施する。同じworkload/cache層でA/B順序を交互にし、各arm最低5サンプルを得る。kernelと全生成、prefillとdecodeを別recordにする。
4. 記録は `.local/ai-experiments/kv-cache/result.json` 等に置き、`compare` で形式と中央値を確認する。未測定テンプレートへ仮の数値を入れない。
5. precision等の宣言した介入条件を除きconditionsを一致させる。許容する差：**なし（共通実行条件は完全一致）**。p95、品質、メモリ、長期安定性、誤差幅は別途人が判断する。
6. 結果には良化だけでなく遅化・棄却・未確認も残し、単発観測を保証値にしない。

## 採用・撤退・復帰

採用目標：long contextで容量/帯域目的達成、pp/tg非回帰、残量リーク0。

撤退条件：context/型を変えて速度比較、品質失敗、容量悪化なら旧layout。

switchは既定OFF。失敗時はこの改善だけをOFFにし、以前の検証済みSELF/archive/config/cache namespaceへ通常終了・idle確認後に戻す。
強制kill、曖昧なGPU資源の手動解放、firmware更新、system領域変更を復帰方法にしない。
今回の作業ではこの切替も実施しない。

## 対象差分の分離

準備commitはこのdirectoryのplan・verification・result templateだけを追加する。
後日の実装差分はこの改善の一要因に絞り、対象source manifestとこのbranchのcommitを対にして残す。
採用するまでmainへmergeしない。複数改善を併用する評価は別integration branchで行う。
