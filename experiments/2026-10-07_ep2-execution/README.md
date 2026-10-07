# EP2 CPU実行

[実装・固定計画・検査範囲](result.md)、[開始・最新確認](launch_result.md)。前回の凍結仕様は [escort-approach-ranking](../2026-10-07_escort-approach-ranking/result.md)。

編集・スタブ/保存原票検査（ローカルの実ASRC/Ray/torch禁止）:

```bash
.venv/bin/python experiments/2026-10-07_ep2-execution/build.py
.venv/bin/python experiments/2026-10-07_ep2-execution/verify.py
```

ソース/Notebook/固定metadata/verificationをコミットしてから、開始前GET照合とPOST一度を行う。既に監視が動いている場合は追加Save/POSTをしない。開始・停止・復帰は保存版/POST lockを必ず確認する。

```bash
.venv/bin/python experiments/2026-10-07_ep2-execution/start_watcher.py --launch
.venv/bin/python experiments/2026-10-07_ep2-execution/controller.py --status
```

開始コマンドは新しい監視プロセスが必要なときだけ使用する。元のwatcherが生きていれば拒否する。watcherはcaffeinateと連動し、全rawゲート合格時のみ次を開始する。全32 Notebookの終了・失敗時の他系統回収までMacの電源/通信/蓋を開いた状態を保つ。新規開始だけ停止する場合:

```bash
.venv/bin/python experiments/2026-10-07_ep2-execution/controller.py --stop-new
```

生のAPI/出力/重み/controller状態はgitignore対象。token/signed URLを表示・記録しない。Kaggle出力はfetch_kernel.py経由のGETと全inventory SHAで照合し、古い版を最新結果と混同しない。
