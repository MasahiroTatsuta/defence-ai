# LCD 探索660（LC 対 LCD、2026-12-13 凍結）

[設計・判定](../2026-12-13_lcd-design/design.md)。候補の実装：[lcd-source](../2026-12-13_lcd-source/README.md)。負け方の診断：[lcr-diagnostic](../2026-12-13_lcr-diagnostic/README.md)。
前段の関門：[LCR 独立追試](../2026-12-12_lcr-confirmation/result.md) の最終の判定 `noninferior`。

- 土台 LC＝提出ZIP `learnerr0_lc_v120_20261210_experimental.zip`（job の初めに同じ手順で作り直して SHA 一致を確かめる）。候補 LCD＝LCR＋上昇の遅れ（HR(a) を引き金＋60秒から）。
- 相手 HS3・HK2・BMR・B26・A25、H は LCD 対 LC。seed 28381001〜030（監査・予約済み、`lcd_seed_binding.json`）。15job、期限 12/14 23:59 JST。
- 規則の全行再計算：LC は lc_verify（RC → PD → E2 → L2）、LCD は lcd_verify（RC → PD → HR〈遅れ〉→ E2 → HG → L2）、どちらも EVF の control の行は evf_verify。
- 先頭jobの関門：LCD の G の20試合で 4因子の当たった行（E2 20・EVF 1.0・PD 5・RC 10 行/試合）と仕組みの確認 (a)〜(d)。
- LCR 探索の dir から写して候補を替えた。起動は同じ launch.py（slug `defence-ai-ldx`、lock `controller_lc.lock`）。
- 手元検査：`test_check.py`（LCR 探索の実記録：LC 5試合をそのまま、LCR 5試合に遅れを当てはめた写しを LCD として verify_case が通し、改ざん・取り違えを拒否）・
  `test_projection.py`・`test_analyze.py`・`test_slot_gate.py`・`test_launch_retry.py`。
- 実行・再開：`python3 -B control.py`。完了は `all_cases_completion.json` → `python3 -B analyze.py`。回収が `lastRunTime` の食い違いで止まったら `tools/refetch_interrupted.py <attempt> <controller pid>`。
