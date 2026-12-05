# EVL 独立追試880（L2＋EV1、判定J3）の実行dir

[設計](../2026-12-05_ev1-design/design.md) 3〜5章の独立追試。[EVL探索660](../2026-12-05_ev1-exploration/README.md)の判定が `superior`／`noninferior` のときだけ凍結・起動する（`stage.PREVIOUS`、`make_plan.py` が確かめる）。`stop_EVL` なら使わない。

- コード・凍結ZIP（`ev1_source.zip`・`ev1_helpers.zip`）・`source_manifest.json`・`ev1_opponents.json`・seed binding・helpers・`check_test.json` は探索dirと同一bytes。
  違うのは `stage.py`（confirmation、40 unit、20job）・`clock.json`（期限 12/12 23:59 JST）・README・`plan.json`・`local_checks.json`・`release.json`、
  凍結前の手元の検査だけで使う前段の関門の値の確かめ方（`test_projection.py`・`make_release.py`：探索専用の `'G2H_collapses'` を `stage.PREVIOUS['allowed']` に）、
  と `launch.py` の空き枠の確認のやり直し（POST前・attempt dir を作る前の一覧の取得が通信の失敗で落ちたときは、20回続くまでは「枠が無い」と同じ扱いで次の周回にやり直す。
  12/05 15:35 JST に探索の controller が一覧の一時的な HTTPError で止まり、約5〜6時間空いたことへの対処）。Kaggle側のNotebook・計測・Host検査・判定の計算は探索と同じ。
- カード：20job×44戦＝880戦。seed s_u＝28282001+u（探索dirで監査・予約済み）。1 unit＝G（{L2, EVL}×{HS3, HK2, BMR, B26, A25}×{赤, 青}）＋H（EVL対L2×{赤, 青}）。
- 進め方：先頭job `confirmation_0` の全回収・Host独立検査（規則の全行再計算・例外0、GブロックのEVLの20試合で EV1 が当たった行が平均1.5行以上）に合格してから、残り19jobを最大5並列。再試行は2jobまで。
- 判定（`analyze.py`）：探索と同じ judge（SHA a08828e7…6829）。superior の t は 2.0227。最終の判定＝探索と追試の弱いほう。`superior`／`noninferior` → EVL実ZIP7（seed 28286001〜007）、`stop_EVL` → 次の案。
- 並行：slug は探索と同じ `defence-ai<番号>`（一覧の最大＋1）。この controller は枠を譲らない（E2L・EVF の起動が譲る）。
- 凍結の手順：`make_plan.py` → `test_projection.py`（`local_checks.json`）→ `test_analyze.py` → `make_release.py`（`release.json`）→ commit・push → 最新の実行dirから `terminal_cache.json` を写す → `python3 -B control.py`。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`。異常は `live/error.json`／`post_error.json`。回収の停止は `tools/recovery_stall_watch.py` でも見張る。
