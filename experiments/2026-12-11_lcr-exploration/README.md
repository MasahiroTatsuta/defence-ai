# LCR 探索660（LC 対 LCR、2026-12-11 凍結）

[設計・判定](../2026-12-11_lcr-design/design.md)。候補の実装：[lcr-source](../2026-12-11_lcr-source/README.md)。負け方の診断：[lc-hunter-diagnostic](../2026-12-11_lc-hunter-diagnostic/README.md)。
前段の関門：[HG探索](../2026-12-09_hg-exploration/result.md) `superior`（HR の gate は HG の引き金を使う）。LCH探索は `stop_LCH`。

- 土台 LC＝提出ZIP `learnerr0_lc_v120_20261210_experimental.zip`（job の初めに同じ手順で作り直して SHA 一致を確かめる）。候補 LCR＝LC＋HG＋HR。
- 相手 HS3・HK2・BMR・B26・A25、H は LCR 対 LC。seed 28371001〜030（監査・予約済み、`lcr_seed_binding.json`）。15job、期限 12/13 23:59 JST。
- 規則の全行再計算：LC は lc_verify（RC → PD → E2 → L2）、LCR は lcr_verify（RC → PD → HR → E2 → HG → L2）、どちらも EVF の control の行は evf_verify。
- 先頭jobの関門：LCR の G の20試合で 4因子の当たった行（E2 20・EVF 1.0・PD 5・RC 10 行/試合）と HR の仕組みの確認 (a)〜(c)。
- LCH 探索の dir から写して候補を替えた。起動は同じ launch.py（slug `defence-ai-lrx`、lock `controller_lc.lock`＝E2C が譲る）。
- 手元検査：`test_check.py`（LCC の LC の実記録5試合を LC のまま、HG・HR を当てはめた写し5試合を LCR として verify_case が通し、改ざん・取り違えを拒否）・`test_projection.py`・`test_analyze.py`・`test_slot_gate.py`・`test_launch_retry.py`。
- 実行・再開：`python3 -B control.py`。完了は `all_cases_completion.json` → `python3 -B analyze.py`。回収が `lastRunTime` の食い違いで止まったら `tools/refetch_interrupted.py <attempt> <controller pid>`。
