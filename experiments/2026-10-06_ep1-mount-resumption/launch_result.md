# Input126へ変更した不足2診断：172開始

2026-10-06 20:21:21 JSTにdefence-ai172 v1/kernel137316331のrunningをGET確認。実行版e55c772保存後、POST一度。保存4セルSHA・固定image・CPU/Private/offline/TPU Off・Input4 v2/11 v1/126 v1を照合。旧102をInputに指定しない。

監視77294/caffeinate77295稼働。証拠はwatcher_start.jsonとjob01/launchのlaunch_report/live_check/latest-status。最初はseed26100514・Blue・H4の通常A→EP1を同Notebook/CPUで新規実行する。元288秒確認点と全原票一致の基準126を使う。開始直後のrunningだけではマウント完了/対戦完走と扱わず、原票回収後に確認する。

現在は継承14/16・新規0/2・性能0/160検証。最初2試合の原票合格後だけ元160比較を最大2系統で自動開始・回収・独立検査。全段階合格時の予定最終192 v1。追加手動Save/POSTは不要。旧124/129/151 error/原本/lock、EP1/NN/Agent/L50/ZIP/no_candidate_selectedを保持する。

Inputマウントの原因と代替原票一致は [修復検証](result.md)。新実行の完走と性能はまだ未確認。Macの電源・通信・蓋を開けた状態を維持する。
