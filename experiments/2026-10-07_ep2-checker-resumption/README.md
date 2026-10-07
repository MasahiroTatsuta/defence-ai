# EP2検査器のPython統一と段階再開

[修正・検査・固定計画](result.md) / [開始状況](launch_result.md)。変更前の保存点は3b654af。旧実験の193/194 complete・195 error、原本414件、POST lockを変更しない。

NotebookホストはJSON/SHAの照合とプロセス起動だけを行い、試合・対比較の原票検査を固定Python3.10へ渡す。選択規則・NN・許容差・重み・提出物は維持する。

```bash
.venv/bin/python experiments/2026-10-07_ep2-checker-resumption/build.py
.venv/bin/python experiments/2026-10-07_ep2-checker-resumption/verify.py
```

継承証拠inheritance.jsonは不変。作り直しや旧195の合格化は行わない。ソースと検査結果のコミット後、live_preflight.pyで全196〜225不存在、Input版/状態/参照コード/image/設定をGET照合する。

```bash
.venv/bin/python experiments/2026-10-07_ep2-checker-resumption/live_preflight.py
.venv/bin/python experiments/2026-10-07_ep2-checker-resumption/start_watcher.py --launch
.venv/bin/python experiments/2026-10-07_ep2-checker-resumption/controller.py --status
```

開始コマンドは未開始時だけ使用する。各新slug/v1にPOST一度のみ。最初196は同CPUの読取り1対、合格後最大2系統。4戦継承＋新20診断の正式24戦/全観測8分類/未観測死亡guard後のみ新160比較へ進む。各段階最初の1対は単独。失敗時は新規停止、他系統を回収する。ネットワーク再試行は同じ保存版へのGETのみ。

監視とcaffeinateが必要な間はMacの電源・ネットワークを維持し、蓋を開いておく。追加Save Versionは不要。新規開始だけ停止するときはcontroller.py --stop-newを使う。生のAPI/成果物/重み/監視状態はgitignore対象、秘密値やsigned URLを表示しない。
