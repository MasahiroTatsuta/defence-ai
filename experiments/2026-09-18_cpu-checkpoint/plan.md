# GPU保存重みのCPU対戦疎通

保存版30のLearner-2（2 epoch、2,533更新）を実際の評価経路で動かす。
学習時と同じPython Agent・モデル構造・重みを同梱し、ランダム重みへの代替は禁止する。
H4は比較基準のまま。今回の8戦で性能の優劣を判定したり採用したりしない。

- Accelerator: **None (CPU)**。Internet: **On**（環境構築のみ使用）。
- Notebookインポート版のInputは既存の `masahirotatsuta/asrc-simulator-dist` だけ。GitHub Secret不要。
- 4セル全部を置換するか、生成Notebookをインポートし、新規Save & Run All。
- 回収重みをNotebookに同梱するため約6MB。ファイルインポートを推奨。
- 貼付版は保存版30のNotebook OutputもInputへ追加する代わりに、約20KBへ縮小。
  ソースツリーと重みのSHA256を各1個だけ表示し、個別ファイルのハッシュ一覧はセルから除外する。
- セル4はBenchMark/H4 × Red/Blue × 2戦、計8戦を順番に実行。
- 1戦10分、環境構築45分＋CPU版torch導入10分、全体3時間を上限に監視。途中結果を1戦ずつ保存。
  上限は打切り時間であり、完了時間の保証ではない。未完了を成功扱いしない。
- 行動3秒・7.5 GiBを維持。チーム4機の初回モデル構築を含めた時間とプロセス最大RSSも記録。
- 確率的方策を使用し、両陣営を確認する。Rayの学習は起動しない。
- CPU版torchと指定バージョンで実行する。TensorFlowは未使用のため導入しない。
  オフライン・最終提出ZIPの検査は別途必要。

重みを含む成果物は `checkpoints/2026-09-18_cpu-checkpoint/` に生成（Git対象外）。
再生成は `PYTHONPATH=/tmp/defence_h4_testdeps_20260915 .venv/bin/python experiments/2026-09-18_cpu-checkpoint/build_notebook.py`。
元重みがない場合、保存版30から回収したSHA256一致のLearner-2.pthを指定のrecoveredパスへ戻す。
