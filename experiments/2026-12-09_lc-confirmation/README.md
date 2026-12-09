# LC 独立追試880（L2 対 LC＝L2＋E2・EVF・PD・RC、判定J3）の実行dir

- 前段：[LC探索660](../2026-12-08_lc-exploration/result.md) の判定 `superior`（M +.068、SE .0147、t 4.64、95%下限 +.038、歯止め6つ・4因子の仕組みの確認が成立）。
- 設計・判定式：[lc-design](../2026-12-06_lc-design/run.md)・judge.py（探索と同一bytes）。腕・相手・単位・Notebook・計測・Host検査は探索と同じ。1 unit＝22戦、追試は40 unit（20job×44戦＝880戦）。
- seed：`lc_seed_binding.json`（探索と同一bytes、監査・予約済み）の追試 28332001〜040。実ZIP7は 28336001〜007。
- 期限：2026-12-13 23:59 JST（run.md の期限、`clock.json`）。

## 探索dirとの違い（ほかは同一bytes）
- `stage.py`：PHASE confirmation・40 unit・前段の関門（LC探索の verdict が superior か noninferior）・期限。`clock.json`：期限。
- `make_release.py`・`test_projection.py`：前段の関門の確認を段階ごとにした（探索は LC の選び方、追試は LC探索の判定）。
- `control.py`：lock 名は探索と同じ `controller_lc.lock`。run.md は追試を `controller_lcc.lock` と書いたが、凍結済みの追試4本（E2C・EVFC・PD2C・RCC）の譲る lock の一覧に
  `controller_lcc.lock` が無く、そのままでは LC の追試が追試4本と同じ順になる。run.md の意図（LC を優先し追試4本が譲る）どおりにするため、探索と同じ lock 名にした（起動の順番だけの変更。判定・seed・検査は変えない）。
  HG（`experiments/2026-12-09_hg-exploration`）は両方の名前に譲る。

## 手元検査（12/09、新しい対戦0・POST0）
- `make_plan.py` → `plan.json`（20job、seed 28332001〜040、前段 superior）。
- `test_projection.py`（7項目）・`test_analyze.py`（29項目）・`test_launch_retry.py`・`test_slot_gate.py` すべて合格。`check_test.json` は探索と同一bytes。

## 手順
1. 凍結：上の検査 → `make_release.py`（`release.json`）→ commit・push。
2. controller の起動は見張り（`tools/controller_supervisor.py`）に入れる。どの controller にも譲らない。
3. 完了は `all_cases_completion.json` → `python3 -B analyze.py`。最終＝探索と追試の弱いほう。`superior`／`noninferior` → LC 実ZIP7（seed 28336001〜007）。
4. 止まっていたら `python3 -B control.py` で再開（POST済みの job は再POSTしない）。
