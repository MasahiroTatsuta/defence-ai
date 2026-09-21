# GPU保存重みのCPU対戦疎通

保存版30のLearner-2（2 epoch、2,533更新）を実際の評価経路で動かす。
学習時と同じPython Agent・モデル構造・重みを保存版30から取得し、確定H4だけを同梱する。
ランダム重みへの代替は禁止する。
H4は比較基準のまま。今回の8戦で性能の優劣を判定したり採用したりしない。

- Accelerator: **None (CPU)**。Internet: **On**（環境構築のみ使用）。
- Inputは `masahirotatsuta/asrc-simulator-dist` と保存版30のNotebook Output。GitHub Secret不要。
- 生成Notebookをインポートするか4セル全部を置換し、新規Save & Run All。
- Notebookと貼付版はいずれも保存版30のOutputからソースと重みを読み、H4だけ同梱して約67KB。
  ソースツリーと重みのSHA256を各1個だけ表示し、個別ファイルのハッシュ一覧はセルから除外する。
- セル4はBenchMark/H4 × Red/Blue × 2戦、計8戦を順番に実行。
- 1戦10分、環境構築45分＋CPU版torch導入10分、全体3時間を上限に監視。途中結果を1戦ずつ保存。
  上限は打切り時間であり、完了時間の保証ではない。未完了を成功扱いしない。
- 行動3秒・7.5 GiBを維持。チーム4機の初回モデル構築を含めた時間とプロセス最大RSSも記録。
- 確率的方策を使用し、両陣営を確認する。Rayの学習は起動しない。
- CPU版torchと指定バージョンで実行する。TensorFlowは未使用のため導入しない。
  オフライン・最終提出ZIPの検査は別途必要。

成果物は `checkpoints/2026-09-18_cpu-checkpoint/` に生成（Git対象外）。
再生成は `PYTHONPATH=/tmp/defence_h4_testdeps_20260915 .venv/bin/python experiments/2026-09-18_cpu-checkpoint/build_notebook.py`。
保存版30のNotebook OutputがInputにない場合は、セル1が理由を表示して停止する。
