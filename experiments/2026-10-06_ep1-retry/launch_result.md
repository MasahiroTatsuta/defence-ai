# EP1修正版の最初1対を開始

2026-10-06 15:47:36 JSTに `defence-ai125` 保存版1（kernel 137284050）の `running` を再確認。実行版 `84b8f34` 保存後、2026-10-06 15:45:47 JSTに新規slugへPOSTを一度だけ実施した。

保存した4セルのSHA・CPU/Private/offline/TPU Off・固定環境イメージ・Input defence-ai4 v2/11 v1/98 v1をGET照合。監視PID 73371、スリープ抑制PID 73372の生存も確認した。証拠は `job01/launch/launch_report.json`、`live_check.json`、`latest-status.json`、`watcher_start.json`。

最初は seed26100510・Red・H4 の通常A_reference→EP1_readonlyの2試合を同じNotebook/CPUで新規実行する。原票検証は診断0/16、性能0/160。最初2試合のNotebookが実行中、残り174試合は段階ゲート待ちで、実完走・NN側録の中立性・改善は未確認。

最初1対の原票が合格した場合だけ残り6読取り診断へ進む。全8読取り合格後に8動作診断、全16診断合格後に新20 seedの160比較を最大2系統で自動開始・回収・独立検査する。異常時は新規開始を停止し、既に動く別系統は回収する。全段階合格時の予定最終は `defence-ai150` 保存版1。手動のSave/POST追加は不要。

RNG・UUID検査修正は実原票1548推論、確率的stub、異常注入、診断・比較検査経路、全26 Notebookを含む軽量9群に合格した。EP1規則・Agent・重み・実行制限・統計条件は維持。旧124のerror/原票/lock/実行コードを保持し、その完走Aは新しい同CPU対に再利用しない。性能評価と正式採否は未確定、`no_candidate_selected` を維持する。

自動監視の継続にはMacの電源・通信と、蓋を開けた状態が必要。クラウドの実行中NotebookはMacの監視とは別に進む。
