# PS5 RADV idle-marker実験

対象はMOSS/LLM共通のVulkan実行基盤。アプリの行列積やFFNは変更していない。
通常のnative起動に限定した最小プログラムで対照を先に確認した。
`experiment/ai-profile` の対照記録は[こちら](../profile/minimal-vulkan-20261021.md)。

## 実装した一要因

Mesa `1ba9874f478657ccf6da72ce55f0260164cc0bd0` の
`radv_ps5_queue_poll()` に、cached completedとsubmitted snapshotが一致する場合の
早期returnを追加した。完了を新たに推定せず、既にGPU markerから確認した値を返す。
同時に新しいsubmitが生じても、その新しいsequenceを完了済みとして返さない。
このbuildのMesa atomicsはacquire load / acquire-release CASを使用する。

未完了時のmarker flush/read/CAS、barrier、timeout、spin/sleep、GPU ringとbufferの
寿命は維持している。ハードウェア命令の対応表、精度、wave、cache policyの変更はない。

候補archive SHA256:
`5b80b8f7ca6ec5294fb8aab7320a006ad6c4064ec1eab8d7c7aefbffc907471e`。
704個すべてのELF memberを照合し、`winsys_ps5_radv_ps5_winsys.c.o` の1個だけが
変わった。元のMesa checkoutとarchiveは変更していない。対応patchと手動build手順は
[driver/mesa](../../../driver/mesa/README.md)。

## 確認済み・未確認

実際の関数をhost harnessへ抽出し、idle、未完了、進捗、snapshot後の新submit、
10,000回の繰り返しpoll、32-bit markerのwrapを確認した。これは決定的なモデルであり、
すべての並行実行や故障処理を証明するものではない。

最初の実機A/Bは両armとも3ケース×37回、計111回ずつで全readback・fence成功。
warm 31回の中央値で、最小dispatchのwallは36.404→36.484 µsだった。
明確な全体短縮はなく、ここから画像生成やLLMの高速化を主張しない。
この比較ではshaderのテキスト改行が変わったが、生成したSPIR-V headerのSHA256は
両方とも `5a59363951f8bcb5e8075062a20698452adb8bafcc80e0729a22840b9bc62ded` で
一致した。main sourceも一致し、実際のGPUプログラムに差はない。

次に同一のv2プログラムで、計算後の完了済みfenceへ10,000回問い合わせるケースを
追加した。6 warmup＋31 warmサンプルで、GPU submitは追加しない。
dispatch全体と問い合わせ単独の効果を分けて扱う。

## v2の実測結果

未変更 `control-007` と候補 `idle-marker-003` は同一main source、shader、SPIR-Vで、
両armとも111回のreadback・fence成功、各37ブロックの照会もすべて成功した。
対照・候補のSELF SHA256はそれぞれ
`9a94ef175545f4e8950c8a57842ee520906acafdec7b95ea921673bb110950e0`、
`23be62cab1cb58d7af92425fd0d63ea91e6fa891a5eabbcdb5a4f3c204418f78`。
数値はwarm 31ブロックの中央値で、両armとも1回の独立起動だけである。

| 測定 | 対照 | 候補 | 候補の変化 |
| --- | ---: | ---: | ---: |
| 完了済みfence照会、1回換算 ns | 350.3942 | 32.2346 | -90.80% |
| 4096 words × 1、wall µs | 37.206 | 35.603 | -4.31% |
| 4096 words × 32、wall µs | 128.056 | 126.773 | -1.00% |
| 1048576 words × 1、wall µs | 146.098 | 143.291 | -1.92% |

照会の値は「1万回ループの時間÷1万」の31ブロック中央値であり、個別呼出しの
レイテンシ分布ではない。hot loopとAPIの負担を含む。この経路の短縮は観測できたが、
v1で最小dispatchのwall差がなかったことやGPU spanの変動もあり、dispatch全体の
安定した改善率はまだ確定しない。画像生成・LLMの短縮率へ外挿しない。

shareableな全summaryは [対照v2](control-v2-summary.json)、
[候補v2](candidate-v2-summary.json)、[候補v1](candidate-v1-summary.json)。
[driver build](driver-build.json) は差分memberとhashのみを記録し、個人のpathを含まない。
この結果は改善経路を絞る初期検証であり、production採用や全Vulkan互換性の証明ではない。

## 採用条件

候補は既定OFFで、明示してリンクした最小probeだけに使用する。
現行MOSS/LLMのドライバーへは配備しない。少なくとも独立した起動を交互順で
5組以上測り、対象経路の差がばらつきを超え、dispatch p95の悪化がなく、未完了fence、
timeout、multiqueue、数値・メモリ・長時間安定性の回帰試験を通るまで採用しない。
GPU timestampはperiod 10 nsの報告値を使う暫定計測で、精度の外部検証は未完了。

fence照会だけが速くなっても、その呼出しが推論のクリティカルパスにあると確認できる
までは推論短縮率を見積もらない。初回A/Bが示すとおり、GPU演算やsubmitが支配的な
構成では効果が小さい可能性がある。結果に関係なく通常OSでprobeを閉じ、独立して
所有者の消滅を確認し、保存済みの元MOSS artifactと起動手順へ戻す。

## 実行基盤の失敗を混ぜない

payload向けruntime providerの混入、app0とdownload0の取り違え、Windows改行の
PID許可ファイルはGPU実行許可前の失敗として分離した。最終手順では実際のnative
所有者を照合後、厳密なLFのPID許可を一時ファイルからatomic renameで公開した。
これらの失敗を性能サンプルやドライバーのGPU障害に数えない。
CI/GitHub Actionsは無効・run count 0を確認し、実行していない。

## 元環境への復帰

最後のprobeを通常OSで閉じ、別のプロセス観測で所有者の消滅を確認した。
元MOSSのSELFを開始前と同じSHA256で復元し、既存14数値ゲート・Turbo/upload・
16 fusion readback・選択済み20 kernel readbackを既存手順で確認した。
nativeとOpenAI互換gatewayは実際のPID/開始時刻の一致、ready、queue 0、
service契約の維持、fault retentionなしを確認した。新しい画像生成は投入していない。
候補driverはMOSSへ配備しておらず、LLMの性能・品質検証も未実施である。
通常の再起動による現在のprivate認証contextはローカルの復帰記録へ保存した。
