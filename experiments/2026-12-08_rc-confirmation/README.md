# RC 独立追試880（L2 対 RCL、判定J3）の実行dir

- 前段：[RC探索660](../2026-12-06_rc-exploration/result.md) の判定 `noninferior`（M +.0175、SE .0086、t 2.03、95%下限 −.0001、歯止め6つ成立）。
- 設計・判定式：[rc-design](../2026-12-06_rc-design/design.md)・[judge.py](../2026-12-06_rc-design/judge.py)（探索と同一bytes、SHA `2343d8f2…be78`）。実装：[rc-source](../2026-12-06_rc-source/README.md)。
- 腕（土台 L2・候補 RCL）・相手・単位・Notebook・計測・Host検査・判定式は探索と同じ。1 unit＝22戦、追試は40 unit（20job×44戦＝880戦）。
- seed：`rc_seed_binding.json`（探索と同一bytes、監査・予約済み）の追試 28322001〜040。実ZIP7は 28326001〜007。
- 期限：2026-12-13 23:59 JST（design.md の期限、`clock.json`）。

## 探索dirとの違い（ほかは同一bytes）
- `stage.py`：PHASE confirmation・40 unit・前段の関門（RC探索の verdict が superior か noninferior）・期限。`clock.json`：期限。
- `control.py`：lock 名 `controller_rcc.lock`（ほかのどの controller の起動の譲りにも入らない）。
- `launch.py`：[PD2C](../2026-12-08_pd2-confirmation/README.md) の launch.py と同一の手順で、slug の接頭辞（`defence-ai-rcc`）・freezeコミットの文言（RC）・説明だけが違う。RC探索の launch.py に比べて足したのは次の3つ。
  - ほかのどの controller にも枠を譲る `LOCK_NAMES`（優先は最後）。
  - 入力の確認（attempt dir を作った後・POST前）の通信の失敗のやり直し（PD2で足したもの、検査 `test_launch_retry.py` → `launch_retry_checks.json`）。
  - slot_gate（E2C・EVFC・PD2C と同じ、検査 `test_slot_gate.py` → `slot_gate_checks.json`）。
- `platform_api.py`：一覧は `slot_gate.shared_kernel_listing` から取る（E2C・EVFC・PD2C と同じ1行）。
- `slot_gate.py`：正本 [api-429](../2026-12-06_api-429/) の写し（`ALL_LOCK_NAMES` に `controller_rcc.lock`・`controller_lcc.lock` を足した版。PD2C の写しはその前の版）。
- `make_release.py`：除外に `controller_rcc.lock`、前段の関門の確認を段階ごとに、slot_gate と入力のやり直しの検査の合格を凍結の条件に足した。
- `test_projection.py`：前段の関門の確認を段階ごとにした。ほかの検査は同じ。

## 手元検査（12/08、新しい対戦0・POST0）
- `make_plan.py` → `plan.json`（20job、seed 28322001〜040、前段 noninferior）。
- `test_projection.py`（7項目）・`test_analyze.py`（16項目）・`test_launch_retry.py`・`test_slot_gate.py` すべて合格。`check_test.json` は探索と同一bytes。

## 手順
1. 凍結：上の検査 → `make_release.py`（`release.json`）→ commit・push。
2. controller の起動は見張り（`tools/controller_supervisor.py`）に入れる。ほかのどの controller にも枠を譲る。
3. 完了は `all_cases_completion.json` → `python3 -B analyze.py`。最終＝探索と追試の弱いほう。`superior`／`noninferior` → RCL 実ZIP7（seed 28326001〜007）。
4. 止まっていたら `python3 -B control.py` で再開（POST済みの job は再POSTしない）。
