# EP1不足2診断：151 errorを回収・新規停止

**現在は停止**: 2026-10-06 19:31:47 JSTに151 v1/kernel137310758のerrorを検出。出力0/ログ[]/原因欄空、API6原本を保存しfailed_recoveredとして監視は正常終了。実行中0・両PID終了。診断14/16・新規0/2・性能0/160、後続POSTなし。
[再開後の失敗回収・次の確認](../2026-10-06_ep1-resumption-recovery/result.md)。

以下は開始時の記録（現在の稼働状態ではない）。

2026-10-06 19:31:15 JSTに `defence-ai151` 保存版1（kernel137310758）のrunningをGETで再確認。実行版b6b558c保存後、2026-10-06 19:30:52 JSTにPOSTを一度だけ実施し、保存4セルSHA・固定image・CPU/Private/offline/TPU Off・Input defence-ai4 v2/11 v1/102 v1を照合した。

監視PID 76327、スリープ抑制PID 76328が生存。証拠は `watcher_start.json`、`job01/launch/launch_report.json`、`live_check.json`、`latest-status.json`。新規実行前に旧129もGET確認し、error・出力0・ログ[]が継続、原因未確認だった（source_statusの原本）。旧版/lock/失敗原本は保持する。

最初は不足条件seed26100514・Blue・H4の通常A→EP1の2試合を同じNotebook/CPUで新規実行。現在は継承診断14/16、新規診断0/2、性能0/160を原票検証済みとして計数する。2試合のNotebookが実行中、性能160試合は待機。実完走・この条件の288秒確認点と介入前完全一致・改善はまだ未回収。

確認済み14は実原票/全NN/全同CPU対の再検査と全SHAで継承した。最初2試合も原票合格して診断16/16になるまで後続POSTを禁止する。全診断合格後だけ、元の20 seed/赤青/相手/順序の160比較を最大2系統で自動開始・回収・独立検査する。全段階合格時の予定最終はdefence-ai171 v1、手動Save/POSTの追加は不要。

空出力はAPI6原本を保存して失敗と記録し、archive/原票整合の異常時は新規開始を止めて動く別系統を回収する。通信中断は同保存版のGETだけで取得を再開する。CPU選別やPOST再送を加えない。新規性能・正式採否は未確認、no_candidate_selected/Agent/L50/ZIPを保持する。

Macの電源・通信を維持し、蓋を開けた状態で自動監視を継続する。今回の実行は8群の軽量検査に合格しているが、新しい実対戦の合格は原票回収後に判断する。
