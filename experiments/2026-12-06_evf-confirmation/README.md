# EVF 独立追試880（L2 対 LF、判定J3）の実行dir

- 前段：[EVF探索660](../2026-12-05_evf-exploration/result.md) の判定 `noninferior`（M +.0183、SE .0122、t 1.50、95%下限 −.0067、歯止め6つ成立）。
- 設計：[evf-design](../2026-12-05_evf-design/design.md)（判定式 judge.py は探索と同一bytes、SHA `ebe02984…d512`）。実装：[evf-source](../2026-12-05_evf-source/README.md)。
- 腕・相手・単位・Notebook・計測・Host検査・判定式は探索と同じ。組（土台 L2・候補 LF）は探索の freeze で固定した `pair.json`（同一bytes）。
- 1 unit＝22戦（G：{L2, LF}×{HS3, HK2, BMR, B26, A25}×{赤, 青}＋H：LF対L2×{赤, 青}）。追試は40 unit（20job×44戦＝880戦）。
- seed：`evf_seed_binding.json`（探索と同一bytes）の追試 28302001〜040。実ZIP7は 28306001〜007。

## 探索dirとの違い（ほかは同一bytes）
- `stage.py`：PHASE confirmation・40 unit・前段の関門（EVF探索の verdict が superior か noninferior）・期限。
- `clock.json`：期限 2026-12-13 23:59 JST（design.md 6章）。
- `control.py`：lock 名 `controller_evfc.lock`（ほかの探索・LC・E2C の枠の譲りから外れる）。
- `launch.py`：`LOCK_NAMES` に E2・EVF・PD・RC・PD2・LC の探索と E2C の lock を入れ、ほかのどの controller にも枠を譲る（空き枠が 1+k 以上のときだけ起動）。
- `make_release.py`：除外に `controller_evfc.lock` を足しただけ。
- slug：`defence-ai-fc<番号>`（launch.py に探索のときから定義済み）。

## 手順
1. 凍結：`make_plan.py` → `test_projection.py`（`local_checks.json`）→ `test_analyze.py` → `make_release.py`（`release.json`）→ commit・push → 最新の実行dirから `terminal_cache.json` を写す。
2. controller の起動は見張り（`tools/controller_supervisor.py`）が行う：RC・PD2・E2C が全jobを起動し終えた後（一覧を取る controller を同時に2〜3つに保つ）。
3. 完了は `all_cases_completion.json` → `python3 -B analyze.py`。最終＝探索と追試の弱いほう。`superior`／`noninferior` → LF 実ZIP7（seed 28306001〜007）。
4. 止まっていたら `python3 -B control.py` で再開（POST済みの job は再POSTしない）。
