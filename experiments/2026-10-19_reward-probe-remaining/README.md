# D0残6戦の実測・全回収・中立性検証

最初2戦の全回収証拠を再監査し、検査済み計測byteを維持して残りH4青・固定L50赤青の通常/詳細各1戦を実行する。

- 実行先: defence-ai286保存版1、CPU/Private/offline/固定image/Input226・270・285各v1。
- seed26110100、C0/H4のZIP/重み、R0係数、3秒/7.5GiB・CPU4、cold開始、全8カードの順序を維持。
- Notebookでも285 Inputの全SHAと最初1対を再検査し、その後にremaining段階だけを実行。
- watch.pyが30秒ごとに状態を監視し、終端で全回収。Codexも同じセッションでエラー修正・独立検査まで対応。
- 検証済み計測ロジックの変更、学習、性能比較、提出は行わない。

現在の実状態はwatch_state.json、保存版ログはjob01/live。最終結果はresult.mdを参照。
