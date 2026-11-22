# R1 学習（2026-11-23〜）

[R1設計](../2026-11-21_gpu-retrain/design.md) 7章（固定）の (a) CPUの通し確認と (b) GPU学習。データは非公開Dataset `masahirotatsuta/defence-ai-r1-data`（[一致検査](../2026-11-23_r1-kaggle-check/result.md)済み）。

- `helpers/train_r1.py`・`r1lib.py`：experiments/2026-11-22_r1-data と同じ。追加は2点：Kaggleが展開して置く `index.json` をそのまま読む、`--workers` で試合の読み込みを別プロセスで先読み（手元で workers 0 と 2 の学習結果がbit一致）。
- `helpers/r1_load_check.py`：出来た model.pth をR0の提出パッケージの重みとSHAだけ替えた複製に入れ、提出Policy（getUserPolicy）として読み込み、記録した観測で1陣営ぶん行動を出す。
- `build.py`：R1一致検査と同じ環境セル（docker image・Input・配布v1.2.0）＋学習・読込確認のセル。`verify.py`：Host側の照合（torchなし）。
- (a) `cpu_dryrun_0`：Kaggle CPU、32試合・1 epoch・8試合/更新・先読み3。GPU 0。時間を測ってGPUの予算に使う。
- 起動：`python3 -B control.py`、通知：`wait_event.py`。
