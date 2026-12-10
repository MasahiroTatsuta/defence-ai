# LCH（LC＋HG）の実装と手元検査

設計・判定式：[design.md](../2026-12-10_lch-design/design.md)・[judge.py](../2026-12-10_lch-design/judge.py)。新しい対戦0、POST0。

- 候補ZIP `LCH_candidate.zip`（Git対象外）：LC の提出ZIP（SHA 27f0919d…）と違うのは `s1_adapter.py`・`s1_arm.py`（RAID_GUARD=True と説明1文）・`hg_reference.py`（HGL と同一bytes）だけ。`package.py` が作る（`candidate_manifest.json`）。
- `test_agent.py` → `local_checks.json`：adapter が「LC＋HG の行だけ」「HGL＋PD2 の直しだけ」であることを行の単位で確かめる（行動の検査は HG・LC それぞれの手元検査と、探索の先頭jobの全行再計算に任せる）。
- `test_verify.py` → `verify_checks.json`：Host検査器 `verify/lch_verify.py`（RC → PD → E2 → HG → L2）が、LC追試の実記録60試合に HG を当てはめた写し（40,223行、PD も再計算）を受け入れ、改ざん13種を拒否。
- 主張しないこと：Kaggle 上での動作・性能は未確認（探索の先頭jobで確かめる）。
