# LCR 独立追試880（LC 対 LCR、2026-12-12 凍結）

[設計・判定](../2026-12-11_lcr-design/design.md)。前段の関門：[LCR探索](../2026-12-11_lcr-exploration/result.md) `noninferior`（M +.0139、仕組みの確認3つとも満たす）。

- 土台 LC＝提出ZIP `learnerr0_lc_v120_20261210_experimental.zip`、候補 LCR＝LC＋HG＋HR（探索と同じbytes）。相手 HS3・HK2・BMR・B26・A25、H は LCR 対 LC。
- seed 28372001〜040（探索と同じ監査・予約、`lcr_seed_binding.json` は探索と同じbytes）。20job、期限 12/15 23:59 JST。slug `defence-ai-lry`。
- 判定は探索と同じ J3（`judge.py`）。最終の判定は探索と追試の弱いほう（探索が noninferior なので、最終は最もよくて noninferior）。通れば LCR 実ZIP7（seed 28376001〜007、期限 12/16 23:59）。
- 先頭jobの関門は探索と同じ（LCR の G の20試合で4因子の行数と HR の仕組みの確認 (a)〜(c)）。

## 探索dirとの違い（ほかは同一bytes）
- `stage.py`：PHASE confirmation・40 unit・前段の関門（LCR探索の verdict が superior か noninferior）・期限。`clock.json`：期限。
- 凍結物：`lcr_source.zip`・`lcr_opponents.json` は探索と同じbytes。`lcr_helpers.zip` は ZIP の時刻だけが違い、中のファイルは探索と同じ（`source_manifest.json` の helpers_members が一致）。
- `terminal_cache.json`（終わった kernel の状態の控え）を探索から写した（凍結の照合の対象外。初回の一覧の確認を短くするだけ）。

## 手元検査（12/12、新しい対戦0・POST0）
- `make_plan.py` → `plan.json`（20job、seed 28372001〜040、前段 noninferior）。
- `test_check.py`（LC 5・LCR 5、拒否11）・`test_projection.py`（7項目）・`test_analyze.py`（23項目）・`test_slot_gate.py`・`test_launch_retry.py` に合格。
