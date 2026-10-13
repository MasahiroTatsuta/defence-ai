# H4最終ZIPの新版オフライン4戦・独立監査

全4戦の回収原票を別stdlib実装で再検査し、梱包・実行確認に合格。対戦エラー0。
性能への標本追加0、実投稿なし。勝敗は動作検査の合格条件に使っていない。

確認日時: 2026-10-13T08:09:21.180718+00:00。保存source commit `d23b641`。

全216原本・19,354,683 bytesのinventoryと全SHAを照合。
244/245各保存版1・実4セル・固定image・CPU/Private/Internet Off・Input226版1/新版Dataset版1を照合。
最新GET証拠は監視器が保存したlaunch/latest-*とAPI原本を使用し、本監査は外部通信しない。

最終ZIP 15,433 bytes、SHA256 `7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5`。
CRC/flat/内部5SHA、Desktopコピー、実FinalH4展開先、4関数実呼出し/resetの証拠と
各試合のactualPolicyのclass/module_file/SHAを照合。元L50/重みと短縮候補2ファイルのSHAも固定条件と一致。

| 相手 | H4陣営 | 得点 | 勝敗 | 初回行動 秒 | 両軍行動最大 秒 | RSS GiB |
|---|---|---:|---|---:|---:|---:|
| H4_BenchMark | Red | 0.730000000 | 勝 | 0.001048825 | 0.001334723 | 0.824944 |
| H4_BenchMark | Blue | 0.800000000 | 勝 | 0.000721796 | 0.001098671 | 0.826118 |
| H4_L50 | Red | 0.225000000 | 敗 | 0.000784680 | 0.425181313 | 0.863659 |
| H4_L50 | Blue | 0.708487179 | 勝 | 0.000657032 | 0.356821435 | 0.861702 |

初回込み両軍行動最大 0.425181313秒、最大RSS 0.863659 GiB。
各試合は別cold process、warmupなし。全呼出し3秒未満・RSS7.5GiB未満・CPU4、
L50相手はScope実呼出し/復元/entries=exits/fixed ASTを確認。
原Hit/発射数・spent_timeから60桁Decimalで得点とtime bonusを独立再計算し、保存集計と一致。

この結果は固定新版Kaggleでの提出物確認。投稿サーバーの実wheel/受理/ランキング/選択は未確認。
既知TensorFlow dependency metadata競合2件は環境原票のまま保持している。
監査では既存検査器をimportせず、Torch/ASRC/Ray/モデル/pickleの実行・新規対戦・外部GET/POSTは0。

[独立検証JSON](verification.json) / [監査ソース](audit.py)
