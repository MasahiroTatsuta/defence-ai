# 全176試合を回収完了・EP1は今回は不採用

2026-10-07、診断16/16＋性能160/160、対戦エラー0。全172〜192 v1 complete、継承125/126/127/128/130を含む26 Notebookの版/実4セル/設定/image/Input/原票を再検査。主H4差−0.008982/SE0.020366＝−0.441 SE、BenchMark＋0.381 SE、採用基準未達/no_candidate_selected。最終192 v1、監視は05:01:12 JSTに完了し両PID終了・実行中/待機0。追加Save/POSTとMacの常時稼働は不要。Agent/L50/ZIPと旧失敗を保持、独立追試は未開始。
[最終回収・統計・判断](../2026-10-07_ep1-final-recovery/result.md)。

以下は開始・途中確認の履歴。

# Input126で復旧・診断16/16完了、性能比較開始

**2026-10-06 20:32:03 JST確認**: 172 v1はcomplete、全139原本/新2048推論/288秒変更/介入前一致/target-onlyを検査成功。旧14＋新2で診断16/16完了。173/174 v1 running・保存コード/設定/image/Input版照合、性能0/160検証（16試合分のNotebook実行中/144待機）。監視稼働、マウント回避を実結果で確認、性能改善は未確認。
[復旧確認と全診断結果](../2026-10-06_ep1-mount-confirmation/result.md)。

以下は開始時の履歴。

2026-10-06 20:21:21 JSTにdefence-ai172 v1/kernel137316331のrunningをGET確認。実行版e55c772保存後、POST一度。保存4セルSHA・固定image・CPU/Private/offline/TPU Off・Input4 v2/11 v1/126 v1を照合。旧102をInputに指定しない。

監視77294/caffeinate77295稼働。証拠はwatcher_start.jsonとjob01/launchのlaunch_report/live_check/latest-status。最初はseed26100514・Blue・H4の通常A→EP1を同Notebook/CPUで新規実行する。元288秒確認点と全原票一致の基準126を使う。開始直後のrunningだけではマウント完了/対戦完走と扱わず、原票回収後に確認する。

現在は継承14/16・新規0/2・性能0/160検証。最初2試合の原票合格後だけ元160比較を最大2系統で自動開始・回収・独立検査。全段階合格時の予定最終192 v1。追加手動Save/POSTは不要。旧124/129/151 error/原本/lock、EP1/NN/Agent/L50/ZIP/no_candidate_selectedを保持する。

Inputマウントの原因と代替原票一致は [修復検証](result.md)。新実行の完走と性能はまだ未確認。Macの電源・通信・蓋を開けた状態を維持する。
