# LCD 実ZIP7（凍結・起動 2026-12-14 18時台 JST）

[設計・合否](design.md)。前提：[LCD探索660](../2026-12-13_lcd-exploration/result.md) `superior`（M +.0381）と、[LCD独立追試880](../2026-12-13_lcd-confirmation/result.md) `superior`（M +.0267、t 3.10）→ 最終 `superior`（12/14 18:12 JST 完了）。

**凍結済み**：`plan.json`（7戦・2job、seed 28386001〜007、前段＝追試の `analysis.json` final_label `superior`）・`release.json`。

- 提出用ZIP `learnerr0_lcd_v120_20261213_candidate.zip`（SHA 331fbedb…、4,699,920bytes/35flat、Git対象外）。`python3 -B package_actual.py` で作成（S1a〜LCR の提出ZIP13個とR0を同じ手順で1bit違わず再現できることを先に確認）。LC の提出ZIPとの差は4ファイル、LCR の提出ZIPとの差は3ファイル（`hr_reference.py`・`s1_adapter.py`・`s1_arm.py`）。
- コードは LCR実ZIP7 の dir を写し、LCR→LCD に替えたもの。controller・回収・slot_gate などは LCD追試と同じbytes、helpers は LCD追試と同じ＋`c0_reference.py`。検査器の規則の集計（`verify.rule_checks`）に上昇の遅れの行（`hr_hold_delayed`）を足した。slug `defence-ai-ldz`、lock `controller_lc.lock`、seed 28386001〜007、期限 12/17 23:59 JST。
- `build.py` の freeze 済み（`lcd_source.zip`・`lcd_opponents.json`・seed binding は探索と bytes一致、`lcd_helpers.zip` は c0_reference を足したもの）。

## 手元検査（12/13、POST0）
- `test_slot_gate.py`・`test_launch_retry.py` に合格。
- 前段の関門を仮に LCD探索の判定にした試運転で、`make_plan.py`・`test_projection.py`（拒否10）・`test_analyze.py`（拒否20）に合格。試運転の `plan.json`・`local_checks.json` は使わない（消して、関門を元に戻した）。

## 凍結の手順（1〜3は12/14 実施済み）
1. `python3 -B make_plan.py` → `plan.json`（前段＝追試の final_label）。
2. `test_projection.py`（拒否10）・`test_analyze.py`（拒否20）・`test_slot_gate.py`・`test_launch_retry.py` に合格。
3. この README を凍結版に書き直し、design.md の前提に追試の数字を入れる → `python3 -B make_release.py` → commit・push。
4. `python3 -B control.py` を起動し、受理の後に見張りを立てる。完了は `all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`（提出するかはユーザー）。
