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

## 12/08 凍結し直し：空き枠の確認の呼び出しを減らす（slot_gate、初回POSTの前）

- 一覧API（自分の kernel 約1,200件、12〜13ページ）の 429 で controller が20回連続の失敗に達し、回収待ち→再開をくり返して、同時5枠のうち2枠ほどしか使えていなかった（12/06〜08 に見張りの自動再開21回）。
- `slot_gate.py`（正本 [api-429/slot_gate.py](../2026-12-06_api-429/slot_gate.py)）を足し、`launch.py`・`platform_api.py` から数行で呼ぶ。対戦・seed・判定・POST以降の手順は変えない。
  1. 手元の数え：lock を握られた実行dirの POST済み・未回収の attempt を数え、数＋要る枠が5を超えるなら一覧を取らない（「枠が無い」と同じ扱い、一覧の失敗に数えない）。
  2. 一覧の共有：120秒以内で、写しの後にどこでもPOSTが無ければ、共有の写し（`experiments/2026-12-06_api-429/shared_listing/`、Git対象外）を使う。
  3. 429の共有：一覧が429なら Retry-After（最短120秒）まで、どの controller も一覧を取らない。
- 手元検査 `test_slot_gate.py`（`slot_gate_checks.json`）：数え方・429の共有・写しの使い回しと取り直し・launch.post と live_slots への組み込み。わざと壊した版3つ（launch の呼び出しを外す・回収済みを数える・POST後も写しを使う）をすべて検出。
- 前の `release.json` は `release_before_slot_gate_20261208.json` に名前を変えて残し、`make_release.py` で凍結し直した（POSTはそれまで0）。
- 見張り `tools/controller_supervisor.py` も、`live_slots → slot_gate.shared_kernel_listing → listing` の並びを一覧の失敗と認めるように直した。

## 途中の出来事（条件・seed・再試行枠は不変、対戦の再POSTは0）
- 12/08 21:58〜22:36 JST：confirmation_10（defence-ai-e2c11）の回収が途中（252/807ファイル）で途切れ、その後は Kaggle の `lastRunTime`（照会のたびに変わる）が保存済みの metadata と食い違って `refuse overwrite of original API snapshot` がくり返された（E2L・RC の exploration_13 と同じ型）。
  - 同じ版の807ファイルを別の置き場へ取り直した（GETのみ、1回の一覧で失敗0、`runs/confirmation_10_01/job01/refetch_log_20261208T133015Z.json`）。途中の252ファイルと bytes が全て一致することを確かめた。
  - controller（POSTの途中かもしれないので止めずに、1秒未満だけ一時停止）の間に、途中の原票を消さずに `recovered_interrupted_20261208T1335Z/` へ移し、取り直した分を `recovered/files` に入れた。記録（metadata 等）・inventory・Host独立検査は controller 自身の回収が行い、合格した（`all_raw_independently_verified`、44戦）。
  - 退避分との照合 `interrupted_recovery_compare_20261208T1335Z.json`：metadata の違いは `lastRunTime` だけ、ファイルの食い違い0。
