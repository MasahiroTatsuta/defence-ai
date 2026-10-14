# L50最終ZIPの新版オフライン4戦・独立監査

全4戦の回収原票を別stdlib実装で再検査し、梱包・実行確認に合格。対戦エラー0。
性能への標本追加0、実投稿なし。勝敗は動作検査の合格条件に使っていない。

確認日時: 2026-10-14T12:06:53.282977+00:00。保存source commit `6935993`。

全230原本・37,487,669 bytesのinventoryと全SHAを照合。
248/249各保存版1・実4セル・固定image・CPU/Private/Internet Off・Input226版1/新版Dataset版1を照合。
最新GET証拠は監視器が保存したlaunch/latest-*とAPI原本を使用し、本監査は外部通信しない。

最終ZIP 4,539,323 bytes、SHA256 `e5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994`。
CRC/flat/内部13SHA、Desktopコピー、実FinalL50展開先、4関数実呼出し/resetの証拠と
各試合のactualPolicyのclass/module_file/SHAを照合。元L50/重みと短縮候補2ファイルのSHAも固定条件と一致。

| 相手 | L50陣営 | 得点 | 勝敗 | 初回行動 秒 | 両軍行動最大 秒 | RSS GiB |
|---|---|---:|---|---:|---:|---:|
| L50_BenchMark | Red | 0.500000000 | 分 | 0.330732763 | 0.330732763 | 0.857880 |
| L50_BenchMark | Blue | 0.723888889 | 勝 | 0.362427397 | 0.362427397 | 0.841465 |
| L50_H4 | Red | 0.341333333 | 敗 | 0.359491157 | 0.359491157 | 0.841621 |
| L50_H4 | Blue | 0.500000000 | 分 | 0.377951547 | 0.377951547 | 0.842106 |

初回込み両軍行動最大 0.377951547秒、最大RSS 0.857880 GiB。
各試合は別cold process、warmupなし。全呼出し3秒未満・RSS7.5GiB未満・CPU4、
L50自身のScope実呼出し/復元/entries=exits/fixed ASTを確認。
原Hit/発射数・spent_timeから60桁Decimalで得点とtime bonusを独立再計算し、保存集計と一致。

この結果は固定新版Kaggleでの提出物確認。投稿サーバーの実wheel/受理/ランキング/選択は未確認。
既知TensorFlow dependency metadata競合2件は環境原票のまま保持している。
監査では既存検査器をimportせず、Torch/ASRC/Ray/モデル/pickleの実行・新規対戦・外部GET/POSTは0。

[独立検証JSON](verification.json) / [監査ソース](audit.py)

## 指定Torchソースと開始前の失敗の扱い

[PyTorch 2.7.0の公式ソース](https://raw.githubusercontent.com/pytorch/pytorch/v2.7.0/torch/nn/functional.py)のmask関数ASTは固定runtimeの検査済みASTと一致。実投稿サーバーのwheelに独自変更がないことまでは未確認。旧246/247は対戦前Probe参照名/不要なpsutil依存で停止した検査器エラーとして全原本/失敗/lock保持し、今回4戦は修正後248/249だけを検算した。ZIPと重みは途中で変更していない。

[最新実保存版と出力の再GET](live/verification.json) / [最終確認seal](seal.json)。
