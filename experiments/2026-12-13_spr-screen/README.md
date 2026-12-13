# SPR の試験660（LC 対 SPR、2026-12-13 凍結）

[設計・判定](../2026-12-13_spr-design/design.md)。候補の実装：[spr-source](../2026-12-13_spr-source/README.md)。負け方の診断：[bold-diagnostic](../2026-12-13_bold-diagnostic/)。
大きく狙う最後の案（ユーザー指示 12/13「爆死覚悟で1800〜1900まで上げれそうな案」）。判定は参考で、提出するかはユーザーが決める。
前段の関門：[LCD 探索](../2026-12-13_lcd-exploration/result.md) の判定 `superior`（SPR は LCD に SPR の段を足しただけ）。

- 土台 LC＝提出ZIP `learnerr0_lc_v120_20261210_experimental.zip`（job の初めに同じ手順で作り直して SHA 一致を確かめる）。
  候補 SPR＝LCD＋突破役の先行（突破役2機を最初の200秒〈速攻型を見たら時刻の制限なし〉高度12km で相手護衛へ向け、高く速い相手とのすれ違いを最大45°横へ避ける）。
- 相手 HS3・HK2・BMR・B26・A25、H は SPR 対 LC。seed 28391001〜030（監査・予約済み、`spr_seed_binding.json`。追試用 28392001〜040・実ZIP7用 28396001〜007 も予約）。15job、期限 12/16 12:00 JST。
- 判定 J3（LCD と同じ式・同じ土台なので M をそのまま並べられる）。仕組みの確認は SPR の4つ（働く試合の割合・変えた行の数・高度・速攻型で gate の後に働いたか）。
- 規則の全行再計算：LC は lc_verify（RC → PD → E2 → L2）、SPR は spr_verify（SPR の記録を全行で再計算）→ SPR を戻した行を lcd_verify（RC → PD → HR〈遅れ〉→ E2 → HG → L2）、
  どちらも EVF の control の行は evf_verify。実際の行動（SPR の後）で last_action_obs・dstDir・turn_mask を照合する。
- 先頭jobの関門：SPR の G の20試合で 4因子の当たった行（E2 20・EVF 1.0・PD 5・RC 10 行/試合）と仕組みの確認 (a)〜(d)。
  合格したら残り14jobを起動し、同時に [SPR 実ZIP7](../2026-12-13_spr-zip7/README.md) の前段の関門が開く。
- LCD 探索の dir から写して候補を替えた。起動は同じ launch.py（slug `defence-ai-spx`、lock `controller_lc.lock`）。LCD 追試と枠を分け合う。
- 手元検査：`test_check.py`（LCD 探索の実記録：LC 5試合をそのまま、LCD 5試合に本物の adapter の SPR を当てた写しを SPR として verify_case が通し、改ざん・取り違えを拒否）・
  `test_projection.py`・`test_analyze.py`・`test_slot_gate.py`・`test_launch_retry.py`。
- 実行・再開：`python3 -B control.py`。完了は `all_cases_completion.json` → `python3 -B analyze.py`。回収が `lastRunTime` の食い違いで止まったら `tools/refetch_interrupted.py <attempt> <controller pid>`。
