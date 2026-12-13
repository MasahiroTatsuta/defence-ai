# SPR 実ZIP7（凍結・起動 2026-12-14 03時台 JST）

[設計・合否](design.md)。前提：[SPR の試験](../2026-12-13_spr-screen/README.md) の**先頭jobの受理**（`accepted/exploration_0.json` の status が `all_raw_independently_verified`）。
ユーザーの方針（12/13）により性能の判定は待たない。先頭job（`defence-ai-spx2`）は 12/14 03:04 JST に受理（44試合を Host で独立検査、関門・仕組みの確認を満たす。Host 側の目標点の照合の許容を直して検査し直した経緯は [試験の incidents](../2026-12-13_spr-screen/incidents.md)）。

**凍結済み**：`plan.json`（7戦・2job、seed 28396001〜007）・`release.json`。凍結の前に `build.py` 248行の取り違え（候補の腕を `'LCD'` で引いていた、LCD実ZIP7 から写したときの残り）を `test_projection.py` が見つけ、`'SPR'` に直した。`helpers/spr_verify.py` は試験と同じ Host 側の許容（目標点 相対1e-9）。

- 提出用ZIP `learnerr0_spr_v120_20261213_candidate.zip`（SHA 93a1b595…、4,715,193bytes/36flat、Git対象外）。`python3 -B package_actual.py` で作成
  （S1a〜LCR の提出ZIP13個・R0・LCD の提出用ZIPを同じ手順で1bit違わず再現できることを先に確認）。LC の提出ZIPとの差は5ファイル、LCD の提出用ZIPとの差は3ファイル（`s1_adapter.py`・`s1_arm.py`・`spr_reference.py`）。
- コードは LCD実ZIP7 の dir を写し、LCD→SPR に替えたもの。規則の集計（`verify.rule_checks`）は SPR の試験と同じ（`spr_verify` → `lcd_verify`）。helpers は試験と同じ＋`c0_reference.py`。
  slug `defence-ai-spz`、lock `controller_lc.lock`、seed 28396001〜007（試験と同じ binding）、期限 12/17 23:59 JST。
- `build.py` の freeze 済み（`spr_source.zip`・`spr_opponents.json`・seed binding は試験と bytes一致）。`test_slot_gate.py`・`test_launch_retry.py` に合格。

## 凍結の手順（実施済み）
1. `python3 -B make_plan.py` → `plan.json`（前段＝試験の先頭jobの受理）。
2. `test_projection.py`・`test_analyze.py`（試験の先頭jobの受理記録で模擬）。
3. この README を凍結版に書き直す → `python3 -B make_release.py` → commit・push。
4. （以下は起動後）`python3 -B control.py` を起動し、受理の後に見張りへ足す。完了は `all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`（提出するかはユーザー）。
