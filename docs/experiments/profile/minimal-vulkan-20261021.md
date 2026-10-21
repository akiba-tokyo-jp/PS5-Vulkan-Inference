# 最小Vulkanによるドライバー検証

所有者がPS5側の作業完了と実装・実機検証を許可した後、対象をMOSS/LLM共通の
Vulkanドライバーへ限定した。アプリのFFN変更は採用していない。
`benchmarks/vulkan_minimal` はモデル、GGML、MOSSエンジンをリンクしない。

## 実測した対照

- PS5 Mesa: `1ba9874f478657ccf6da72ce55f0260164cc0bd0`、Mesa 26.2.0。
- 未変更RADV archive SHA256:
  `149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa`。
- 公開PayloadSDK: `b83202be73e930050e00de0f1b4d9ec46c0391bf`。
- probe build `control-005`、SELF SHA256:
  `7070a6e296a02b22f9d00c27f6e8268761e9d42ae794a1dd63cdfb7767ed10df`。
- 1回の通常起動で3ケース。それぞれwarmup 6回＋warm 31回、計111回。
  全要素の整数readback一致、全fence成功、終了記録 `passed failures=0`。
- 各計測区間はログ出力、メモリ確保、command記録、query取得、CPU照合を除く。
  ケース間・サンプル間のCPU準備と永続ログ出力は同一手順。

次は各ケースのwarm 31回の中央値、単位µs。各列の中央値を別々に算出したため
submit＋waitとwallが完全には一致しない。

| ケース | submit | fence待機 | submit〜完了wall | GPU command span |
| --- | ---: | ---: | ---: | ---: |
| 4096 words × 1 dispatch | 22.852 | 13.631 | 36.404 | 3.800 |
| 4096 words × 32 dependent dispatch | 23.174 | 104.081 | 127.254 | 94.840 |
| 1048576 words × 1 dispatch | 36.965 | 107.048 | 144.254 | 101.080 |

GPU列はvalid bits 64、報告period 10 nsから算出した暫定値。バリアを含むcommand
spanであり、外部時計との精度検証は未完了。FP16/INT8 GEMM、コピー帯域、MOSS、
LLMの速度を表す数値ではない。CPU thread時計はwallの外側も囲うため、時計呼出しの
負担によりwallを少し上回りうる。独立した起動の反復・温度変動はまだ評価していない。

## この測定から選ぶ変更

最小ケースではwall約36 µsに対しGPU span約4 µsで、CPU側submit/同期の負担を
削る候補がある。ただし内訳をすべてドライバー負担と断定しない。
本測定の待機は1.5 msのspin閾値に届かず、1 ms sleepの変更を裏付けない。

`radv_ps5_queue_claim()` はretireのためにmarkerを複数回pollする。既に全submitted
sequenceの完了をCPU側で確認済みなら、次のsubmit前にmarkerのcache lineを毎回
flushする必要はない。`experiment/ai-submit-wait` ではこの既知のidle状態だけに
fast pathを入れ、未完了の仕事がある経路・marker flush・timeoutは維持して比較する。
効果量は未測定であり、改善率を予告しない。

## 起動基盤で確認した点

最初のprobeではpayload向けweb/sys/WebKitのruntime providerをリンクし、
GPU実行許可前に終了した。通常のnative `libkernel` へ依存を整理した版は、
実際のPID・開始時刻・title・full app ID・親の独立照合を通過した。
`download0` はapp0や配備元と別のsandbox mountだったため、その実際のパスから
ログを取得し、一度だけPID許可を渡した。曖昧なFTP SIZEは存在確認に使わず、
HTTP 404を確認した。検証後は通常OS終了と別のプロセス消滅確認を完了した。
起動失敗・許可前待機は性能サンプルに含めない。

元のMOSS実行ファイルは完全なhash照合付きで退避している。モデル・設定は
変更していない。CI/GitHub Actionsは実行していない。raw log、接続先、PID、
ローカルprovenance、runtime binaryはprivate保管し、commitしない。
