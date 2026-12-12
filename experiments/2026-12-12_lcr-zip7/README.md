# LCR 実ZIP7（2026-12-12凍結）

[設計・合否](design.md)。前提：[LCR独立追試880](../2026-12-12_lcr-confirmation/result.md)の最終判定 `noninferior`（探索も noninferior）。

- 提出用ZIP `learnerr0_lcr_v120_20261212_candidate.zip`（SHA 14f6caec…e49d、4,697,143bytes/35flat、Git対象外）。`python3 -B package_actual.py` で作成（S1a〜LCの提出ZIP12個とR0を同じ手順で1bit違わず再現できることを先に確認）。LC の提出ZIPとの差は `hg_reference.py`・`hr_reference.py`（追加）と `s1_adapter.py`・`s1_arm.py`。
- 凍結：`build.py`（lcr_source.zip・lcr_opponents.json は探索・追試と bytes一致を照合、helpers に c0_reference.py〈LC実ZIP7と同一bytes〉を足して `lcr_helpers.zip`）→ `make_plan.py`（seed 28376001〜007）→ `test_projection.py`（`local_checks.json`、拒否10）・`test_analyze.py`（拒否20）・`test_slot_gate.py`・`test_launch_retry.py` → `make_release.py`（`release.json`）。
- コードは LCR追試の dir（Notebook・腕の組み立て・controller・回収・規則の全行再計算〈lcr_verify〉）に、LC実ZIP7 の project・select_opponent・カード・合否・提出用ZIPの照合を 3-way で合わせたもの（slug `defence-ai-lrz`、lock `controller_lc.lock`）。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。先頭 `actual_ZIP_0`（H4赤1戦）の全回収・Host独立検査に合格してから `actual_ZIP_1`（6戦）。期限 12/16 23:59 JST。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py` → 提出枠の案（ユーザー判断、投稿はユーザー）。
