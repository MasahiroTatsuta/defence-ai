# LCH 探索660（LC 対 LCH、2026-12-10 凍結）

[設計・判定](../2026-12-10_lch-design/design.md)。候補の実装：[lch-source](../2026-12-10_lch-source/README.md)。前段の関門：[HG探索](../2026-12-09_hg-exploration/result.md) `superior`。

- 土台 LC＝提出ZIP `learnerr0_lc_v120_20261210_experimental.zip`（job の初めに同じ手順で作り直して SHA 一致を確かめる）。候補 LCH＝LC＋HG。
- 相手 HS3・HK2・BMR・B26・A25、H は LCH 対 LC。seed 28361001〜030（監査・予約済み、`lch_seed_binding.json`）。15job、期限 12/13 12:00 JST。
- 規則の全行再計算：LC は lc_verify（RC → PD → E2 → L2）、LCH は lch_verify（RC → PD → E2 → HG → L2）、どちらも EVF の control の行は evf_verify。
- 先頭jobの関門：LCH の G の20試合で 4因子の当たった行（E2 20・EVF 1.0・PD 5・RC 10 行/試合）と HG の仕組みの確認 (a)〜(c)。
- LC 追試の dir から写して腕を替えた。起動は同じ launch.py（slug `defence-ai-lhx`、lock `controller_lc.lock`＝E2C が譲る）。
- 手元検査：`test_check.py`（LCC の LC の実記録5試合を LC のまま、HG を当てはめた写し5試合を LCH として verify_case が通し、7種を拒否）・`test_projection.py`・`test_analyze.py`・`test_slot_gate.py`・`test_launch_retry.py`。
- 実行・再開：`python3 -B control.py`。完了は `all_cases_completion.json` → `python3 -B analyze.py`。回収が `lastRunTime` の食い違いで止まったら `tools/refetch_interrupted.py <attempt> <controller pid>`。
