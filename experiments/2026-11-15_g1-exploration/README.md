# G1探索160戦（2026-11-14承認の最終期P1）

Source655のAgent bytes・315テンソル・閾値・160カード・seedは[11/13設計](../2026-11-13_g1-deadline-performance/design.md)と同一。Notebookのコードセルは検証済みの資源段階と同一で、payload（job・時計）だけが異なる。

- 20job×8戦。先頭jobの全回収・検査合格後に残り19jobを最大5並列。300秒無応答の再POSTは全体で2回まで。
- 判定（事前固定）：`analyze.py`。seed単位のG1−R0が合算で+2SE以上、かつB26・A25それぞれで負でない → 独立追試へ。満たさなければG1は中止。どちらでも提出はR0のまま。
- 期限：2026-11-19 23:59 JST。GPU0、競技投稿0。
- 軽量化：seedの再閉鎖監査とbytes単位の保持台帳は省略（承認済み）。各jobの全出力回収・SHA・公式制限・厳密replay・同seed初期物理一致の検査（`verify.py`）は維持。
- 起動：`python3 -B control.py`（完了済みなら起動しない）。通知：`wait_event.py`。
