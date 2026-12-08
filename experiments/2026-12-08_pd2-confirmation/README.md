# PD2 独立追試880（L2 対 PDL、判定J3）の実行dir

- 前段：[PD2探索660](../2026-12-06_pd2-exploration/result.md) の判定 `noninferior`（M +.0068、SE .0110、t 0.62、95%下限 −.0157、歯止め6つ成立）。
- 設計：[pd2-design](../2026-12-06_pd2-design/design.md)（PD の設計 [design.md](../2026-12-06_pd-design/design.md) 1〜6章をそのまま使う）。判定式 [judge.py](../2026-12-06_pd-design/judge.py) は探索と同一bytes（SHA `3efb8c24…89ce`）。実装：[pd2-source](../2026-12-06_pd2-source/README.md)。
- 腕（土台 L2・候補 PDL）・相手・単位・Notebook・計測・Host検査・判定式は探索と同じ。
- 1 unit＝22戦（G：{L2, PDL}×{HS3, HK2, BMR, B26, A25}×{赤, 青}＋H：PDL対L2×{赤, 青}）。追試は40 unit（20job×44戦＝880戦）。
- seed：`pd_seed_binding.json`（探索と同一bytes、12/06 監査・予約済み）の追試 28342001〜040。実ZIP7は 28346001〜007。
- 期限：2026-12-13 23:59 JST（PD の設計6章の追試の期限、`clock.json`）。

## 探索dirとの違い（ほかは同一bytes）
- `stage.py`：PHASE confirmation・40 unit・前段の関門（PD2探索の verdict が superior か noninferior）・期限。
- `clock.json`：期限 2026-12-13 23:59 JST。
- `control.py`：lock 名 `controller_pd2c.lock`（ほかのどの controller の起動の譲りにも入らない）。
- `launch.py`：
  - `LOCK_NAMES` に E2・EVF・PD・RC・PD2・LC の探索と E2C・EVFC の lock を入れ、ほかのどの controller にも枠を譲る（空き枠が 1+k 以上のときだけ起動）。優先は最後。
  - slot_gate（E2C・EVFC と同じ数行）：POST前の空き枠の確認の前に `slot_gate.precheck`、記録 `slot_policy.json` に `slot_gate`。
- `platform_api.py`：一覧は `slot_gate.shared_kernel_listing` から取る（E2C・EVFC と同じ1行）。
- `slot_gate.py`・`test_slot_gate.py`：正本 [api-429](../2026-12-06_api-429/) の写し（`ALL_LOCK_NAMES` に `controller_pd2c.lock` を足した版）。
- `make_release.py`：除外に `controller_pd2c.lock` を足しただけ。
- `test_projection.py`：前段の関門の確認を段階ごとにした（探索＝V3 の経路 `G2H_collapses`、追試＝PD2探索の判定）。ほかの検査は同じ。
- `test_launch_retry.py`：slug の確認を段階の接頭辞にし（追試 `defence-ai-pdw1`）、slot_gate の手元の数えを偽物に替えた（その検査は `test_slot_gate.py`）。
- slug：`defence-ai-pdw<番号>`（launch.py に探索のときから定義済み）。

## 手元検査（12/08、新しい対戦0・POST0）
- `make_plan.py` → `plan.json`（20job、seed 28342001〜040、前段 noninferior、SHA つき）。
- `test_projection.py`（`local_checks.json`、7項目）・`test_analyze.py`（15項目）・`test_launch_retry.py`（`launch_retry_checks.json`）・`test_slot_gate.py`（`slot_gate_checks.json`）すべて合格。
- `check_test.json` は探索と同一bytes（verify.py・helpers は不変）。

## 手順
1. 凍結：上の検査 → `make_release.py`（`release.json`）→ commit・push。
2. controller の起動は見張り（`tools/controller_supervisor.py`）に入れる。枠はほかのどの controller にも譲るので、E2C・EVFC が全jobを起動した後に進む。
3. 完了は `all_cases_completion.json` → `python3 -B analyze.py`。最終＝探索と追試の弱いほう。`superior`／`noninferior` → PDL 実ZIP7（seed 28346001〜007）。
4. 止まっていたら `python3 -B control.py` で再開（POST済みの job は再POSTしない）。
