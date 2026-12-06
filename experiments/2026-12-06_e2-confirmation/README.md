# E2L 独立追試880（L2＋E2、判定J3）の実行dir

[設計](../2026-12-05_e2-design/design.md) 3〜5章の独立追試。[E2L探索660](../2026-12-05_e2-exploration/README.md)の判定が `superior`／`noninferior` のときだけ凍結・起動する（`stage.PREVIOUS`、`make_plan.py` が確かめる）。`stop_E2L` なら使わない。

- コード・凍結ZIP（`e2_source.zip`・`e2_helpers.zip`）・`source_manifest.json`・`e2_opponents.json`・seed binding・helpers・`check_test.json` は探索dirと同一bytes。
  違うのは次だけ。Kaggle側のNotebook・計測・Host検査・判定の計算は探索と同じ。
  - `stage.py`（confirmation、40 unit、20job）・`clock.json`（期限 12/13 23:59 JST、設計6章）・README・`plan.json`・`local_checks.json`・`release.json`。
  - 凍結前の手元の検査だけで使う前段の関門の値の確かめ方（`test_projection.py`・`make_release.py`：探索専用の `'G2H_collapses'` を `stage.PREVIOUS['allowed']` に）。
  - controller の lock の名前（`controller_e2c.lock`、`control.py` の1行）と `launch.py`（RC探索の起動と同じ手順。下の「並行」）。
- カード：20job×44戦＝880戦。seed s_u＝28292001+u（探索dirで監査・予約済み、`e2_seed_binding.json`）。1 unit＝G（{L2, E2L}×{HS3, HK2, BMR, B26, A25}×{赤, 青}）＋H（E2L対L2×{赤, 青}）。
- 進め方：先頭job `confirmation_0` の全回収・Host独立検査（規則の全行再計算・例外0、GブロックのE2Lの20試合で E2 が当たった行が平均20行以上）に合格してから、残り19jobを進める。再試行は2jobまで。
- 判定（`analyze.py`）：探索と同じ judge（SHA 33ac8141…126b）。superior の t は 2.0227。最終の判定＝探索と追試の弱いほう。`superior`／`noninferior` → E2L実ZIP7（seed 28296001〜007）、`stop_E2L` → 次の案。
- **並行**：slug は `defence-ai-e2c<番号>`。この追試の controller は `controller_e2c.lock` を使い、ほかの実行dirの controller（`controller.lock`・`controller_evf.lock`・`controller_pd.lock`・`controller_rc.lock`・`controller_pd2.lock`・`controller_lc.lock`）が動いていて未起動の job がある実行dirの数を k とすると、空き枠が 1+k 以上のときだけ起動する（探索と LC が先に枠を取る。[LC の事前登録](../2026-12-06_lc-design/design.md)）。POST前の空き枠の確認（一覧）の通信の失敗は、20回続くまでは「枠が無い」と同じ扱いで次の周回にやり直す（`live/listing_retry.json`）。
- 凍結の手順：`make_plan.py` → `test_projection.py`（`local_checks.json`）→ `test_analyze.py` → `make_release.py`（`release.json`）→ commit・push → 最新の実行dirから `terminal_cache.json` を写す → `python3 -B control.py`。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`。異常は `live/error.json`／`post_error.json`。回収の停止は `tools/recovery_stall_watch.py` でも見張る。
