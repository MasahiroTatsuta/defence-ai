# TF2F開始結果（2026-10-05）

2026-10-05回収更新：初回は検査器KeyErrorで停止。基準側1件のみ実対戦完走・原票検査済み、候補側未実行、hidden差は原因未確認。実行中0・残り171未開始。旧error/lockを保持。最新は[回収結果](../2026-10-05_tf2f-recovery/result.md)と[次の修正](../2026-10-05_tf2f-recovery/next_steps.md)を参照。以下は開始時点の記録。

実装・軽量12群を0703c73へ保存後、2026-10-05T01:48:59.093968+00:00 UTCに監視PID50062 / caffeinate50063を開始した。

最初1対2診断を [defence-ai70](https://www.kaggle.com/code/masahirotatsuta/defence-ai70) 保存版1 / kernel137110637へPOST一度で開始。最新GETでrunning、保存4セルSHA・実旧image・CPU/Private/Internet Off/TPU Off・Input4 v2＋11/64/65/66 v1を照合した。両PID稼働確認。

検証済み診断0/12・比較0/160、最初2実行中、残り診断10＋新規比較160待機。実NNの互換性・完走・改善は未回収であり、スタブ合格から成功を推定しない。

最初1対の元TF2アンカー全再現、候補6値以外不変、保存9状態の元/介入NN行動・hidden・RNGとの照合に合格すると残り10診断を71/72へ最大2系統。全12独立原票成功後に73..92で160比較を最大2系統で自動実行・回収・全SHA/原票/統計検査する。異常で新規開始停止、実行中別系統は回収。手動Save/POST追加不要。

Agent/L50/ZIP/元30 helper/共有TF2/旧image/制限・正式no_candidate_selectedを保持。今回は試験中のTF2Fであり採用版ではない。Macの電源/通信・蓋を開けた状態が必要、通常idle sleepは監視中だけ抑制する。

[最新開始GET](launch_observation.json) / [仮説・実装・段階監視](README.md) / [事前固定仕様](design.json)。
