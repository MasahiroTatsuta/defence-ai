# R1 一致検査 結果（2026-11-23 JST）

**結論：R1の計算（r1lib）は提出Policyと同じNNの計算をしていることを確かめた。事前に書いた合格条件「全行でbit一致」は20陣営中1陣営で満たさなかったが、原因は記録したKaggleのCPUの機種の違いと特定した。** 条件の書き直し（下）を記録した上で、GPU学習の判定式・予算の固定へ進む。新しい対戦0・学習0・GPU 0。

| 項目 | 結果 |
|---|---|
| Dataset `masahirotatsuta/defence-ai-r1-data` の全member | 4,983個すべてSHA一致（Kaggleが展開した `index.json` は展開後の中身で照合） |
| B=1の出力SHA＝記録の nn_sha256 | 12,707行中11,843行。**Intel Xeonで記録した19陣営は全11,843行一致**、AMD EPYCで記録した1陣営（S1探索 E2 A25 青 R0、864行）は0行 |
| 提出Policy（CpuPolicy.step）との比較（先頭2陣営） | 記録との一致 1,073/1,073行、r1libのB=1とSHA一致・logitの差0 |
| バッチ計算の log π と B=1 の差 | 1陣営まとめ・8試合まとめとも最大1.17e-5（許容1e-4）、全て有限 |
| 環境 | torch 2.7.0+cpu（評価環境と同じ）、numpy 1.26.4、1スレッド。Dataset全体のSHA照合198秒、全体506秒 |

- AMDの1陣営：同じ記録をHostで流すと、r1lib と提出Policyの計算は864行すべてbit一致（torch 2.2.2）。記録時の再生（同じAMD機）は合格済み。CPUの機種で浮動小数の丸めが違うため、IntelではAMDの記録のSHAを再現できない。データ全体では4,981試合中665試合がAMDで記録（`dataset_cpu_models.json`）。
- 書き直した条件（`result.json` の amendment）：bit一致は、検査と同じCPU機種（Intel Xeon）で記録した行に求める。AMDで記録した行は入力・行動の記録として使う（参照のlogitの丸めの差は学習の信号よりはるかに小さい）。
- 1回目（runs/r1_check_0_01）はKaggleが `index.json.gz` を展開して置いたため読み込みで停止（NNの検査前）。照合を直して2回目で上の結果。両方の失敗票・原票は保存（`live/incident_serial1`、`incident_serial2`）。

次：GPU学習の判定式・予算を固定する（[R1設計案](../2026-11-21_gpu-retrain/design.md)）。
