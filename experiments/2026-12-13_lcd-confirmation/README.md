# LCD 独立追試880（LC 対 LCD、2026-12-13 凍結）

[設計・判定](../2026-12-13_lcd-design/design.md)。前段の関門：[LCD探索](../2026-12-13_lcd-exploration/result.md) **`superior`**（M +.0381、t 2.72、仕組みの確認4つとも満たす）。

- 土台 LC＝提出ZIP `learnerr0_lc_v120_20261210_experimental.zip`、候補 LCD＝LCR＋上昇の遅れ60秒（探索と同じbytes）。相手 HS3・HK2・BMR・B26・A25、H は LCD 対 LC。
- seed 28382001〜040（探索と同じ監査・予約、`lcd_seed_binding.json` は探索と同じbytes）。20job、期限 12/16 23:59 JST。slug `defence-ai-ldy`。
- 判定は探索と同じ J3（`judge.py`）。最終の判定は探索と追試の弱いほう。通れば LCD 実ZIP7（seed 28386001〜007、期限 12/17 23:59）。
- 先頭jobの関門は探索と同じ（LCD の G の20試合で、4因子の行数と仕組みの確認 (a)〜(d)）。
- 実行・再開：`python3 -B control.py`。完了は `all_cases_completion.json` → `python3 -B analyze.py`。回収が `lastRunTime` の食い違いで止まったら `tools/refetch_interrupted.py <attempt> <controller pid>`。
- 見張りは controller の受理の後に立てる（同時に立てると state.json が無くて止まる）。

## 探索dirとの違い（ほかは同一bytes）
- `stage.py`：PHASE confirmation・40 unit・前段の関門（LCD探索の verdict が superior か noninferior）・期限。`clock.json`：期限。
- 凍結物：`lcd_source.zip`・`lcd_helpers.zip`・`lcd_opponents.json`・`source_manifest.json` は探索から写した同じbytes。
- `terminal_cache.json`（終わった kernel の状態の控え）を探索から写した（凍結の照合の対象外。初回の一覧の確認を短くするだけ）。

## 手元検査（12/13、新しい対戦0・POST0）
- `make_plan.py` → `plan.json`（20job・880戦、seed 28382001〜040、前段 superior）。
- `test_check.py`（LC 5・LCD 5、拒否11）・`test_projection.py`（7項目）・`test_analyze.py`（26項目）・`test_slot_gate.py`・`test_launch_retry.py` に合格。
