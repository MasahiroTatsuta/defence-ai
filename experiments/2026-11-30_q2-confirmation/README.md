# Q2 独立追試720（2026-11-30凍結、土台E1）

[設計](../2026-11-30_q2-design/design.md) 5章の独立追試。[探索540](../2026-11-30_q2-exploration/result.md)の判定 `noninferior`（M +.0031、t 0.46、下限−.0107）を受けて行う。

- コード・凍結ZIP（`q2_source.zip`・`q2_helpers.zip`）・`source_manifest.json`・seed binding は探索dirと同一bytes（release.jsonのSHAで照合）。違うのは `stage.py`（confirmation、60 unit、20job）・`clock.json`（期限12/08 23:59 JST）・README・`plan.json`・`release.json` だけ。seed監査の原本（`q2_seed_audit*`）は探索dirにだけ置く。
- 手元の検査（凍結前、このdirで実行）：test_local（20job、構造の変異10種拒否）、test_projection（E1・Q2が候補ZIPと一致、相手E1はE1提出ZIPと同一bytes）、test_tolerance、test_check_local（E1実記録の変換で合格）すべて合格。
- カード：20job×36戦＝720戦。seed s_u＝28213001+u、u_u＝28214001+u（探索dirで監査・予約済み）。G＝s_u×{B26,A25}×{赤,青}×{E1,Q2}、H＝{s_u,u_u}×{赤,青}でQ2対E1（相手E1はE1提出ZIPをKaggle側で再現）。
- 進め方：先頭job `confirmation_0` の全回収・Host独立検査（Q2の24試合で差し替え平均5行以上を含む）に合格してから、残り19jobを最大5並列。
- 判定（`analyze.py`）：探索と同じ judge（SHA bb0bc3c6…9146）。superior の t は 2.0010。最終の判定＝探索と追試の弱いほう。`superior`／`noninferior` → Q2実ZIP7（seed 28216001〜007）、`stop_Q2` → 次の案。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`。異常は `live/error.json`／`post_error.json`。
- 回収の停止の見張り：凍結外の `tools/recovery_stall_watch.py` で `recovery_error.json` が30分以上続く job を通知させる（コード・判定には関わらない）。`lastRunTime` の食い違いで止まったら、原票を `recovered_interrupted_<時刻>` へ退避して同じ版を取り直し、`compare_interrupted.py` の型で照合する（探索 exploration_11 の例）。
