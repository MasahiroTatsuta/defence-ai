# R1 一致検査（Kaggle CPU、2026-11-23）

[R1設計案](../2026-11-21_gpu-retrain/design.md) 6章の「Kaggle CPUで、バッチ計算のlog πが1手ずつの推論と一致する」検査。新しい対戦0・学習0・GPU 0。

- データ：非公開Kaggle Dataset `masahirotatsuta/defence-ai-r1-data`（`dataset_io.py create`／`verify`、[台帳](../2026-11-22_r1-data/pack_manifest.json)の2ZIP。Kaggleは展開して置いた）。
- 標本（`samples.json`）：15実験それぞれで sha256(実験/card_id) が最小の試合と、自己対戦があればその最小の試合の、記録のある全陣営（20陣営・12,707手番）。
- Notebook（`build.py`）：D2探索と同じ docker image・Input・配布v1.2.0のwheelで環境を作り、R0の提出パッケージを展開してから `helpers/r1_check.py` を実行：
  1. Datasetの全4,983memberのSHAを台帳と照合。
  2. r1lib と同じ組み立てで B=1 の forward を1手ずつ行い、出力のSHAが記録時のPolicy.stepのforward出力のSHA（nn_sha256）と**全行で一致**。
  3. 学習と同じバッチ計算（1陣営の機体をまとめる、8試合をまとめる）の log π が B=1 と1e-4以内で一致、全て有限。
  4. 診断：先頭2陣営は提出Policy（CpuPolicy.step）でも流し、nn_sha256 との一致と r1lib との差を記録。
- Host検査（`verify.py`）：全回収物のSHA、Notebook・Input・環境、標本と行数をHostの元原票で数え直して照合、上の合格条件。
- 手元の確認（torch 2.2.2、判定に使わない）：3陣営で、r1lib の B=1 出力は提出Policyのforward出力と全1,148行でbit一致（logitの差0）、バッチとの差は最大1.7e-5。記録のSHAとは版の違いで一致しない（Kaggleで確かめる）。
- 起動：`python3 -B control.py`、通知：`wait_event.py`。合格したら、GPU学習の判定式・予算を固定する。
