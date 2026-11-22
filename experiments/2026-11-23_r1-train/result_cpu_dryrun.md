# R1 (a) CPU通し確認 結果（2026-11-23 JST）

**合格**（`accepted/cpu_dryrun_0.json`、全回収・Host独立検査）。Kaggle CPU（torch 2.7.0、配布v1.2.0の環境）で、非公開Datasetの32試合・1 epoch・8試合/更新・先読み3で train_r1 が最後まで動き、315テンソル（225個が変化、全て有限）の model.pth を出力。r1_load_check で提出Policy（getUserPolicy、strict読込・重みSHA照合）として読み込み、記録した観測で588手を出した（1手最大.159秒）。

| 項目 | 値 |
|---|---|
| 更新 | 4回、1回あたり約75秒（CPU） |
| 保留分8陣営の評価 | 約63秒（CPU） |
| 保留分の P／t／KL（4更新後、診断のみ） | 1.5e-5／2.16／7.7e-5（小さな通しの値で、判定には使わない） |
| Notebook全体 | 1,250秒 |

- 見積もり：CPUでは1 epoch（約515更新）で約11時間かかるので、本番は設計7-4(b)どおりGPUで行う。
- 次：(b) GPU学習 `gpu_train_0`（T4、Internet有効、Python 3.10のvenvに torch 2.7.0・numpy 1.26.4・gymnasium 1.0.0、NNの計算に要る ASRCAISim1 のpure Python部品だけの殻。殻と提出ZIPの組み合わせは手元の小さな学習でbit一致を確認）。GPU枠：週108,000秒のうち使用0（11/28更新）。学習後の関門は `gate.py`（7-2）。
- 制御の記録：(a)の完了票は `cpu_dryrun_completion.json` に名前を替えて保存し、同じcontrollerで(b)へ進む。
