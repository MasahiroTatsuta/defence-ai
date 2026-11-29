# E1 独立追試720（2026-11-29凍結、土台L2）

[設計](../2026-11-28_e1-design/design.md) 5章の独立追試。[探索540](../2026-11-28_e1-exploration/result.md)の判定 `superior`（M +.0096、t 2.38、下限+.0015）を受けて行う。

- コード・凍結ZIP（`e1_source.zip`・`e1_helpers.zip`）・`source_manifest.json`・seed binding は探索dirと同一bytes（release.jsonのSHAで照合）。違うのは `stage.py`（confirmation、60 unit、20job）・`clock.json`（期限12/07 23:59 JST）・README・`plan.json`・`release.json` だけ。seed監査の原本（`e1_seed_audit*`）は探索dirにだけ置く。
- カード：20job×36戦＝720戦。seed s_u＝28203001+u、u_u＝28204001+u（探索dirで監査・予約済み）。G＝s_u×{B26,A25}×{赤,青}×{L2,E1}、H＝{s_u,u_u}×{赤,青}でE1対L2（相手L2はL2提出ZIPをKaggle側で再現）。
- 進め方：先頭job `confirmation_0` の全回収・Host独立検査（E1の24試合で差し替え平均20行以上を含む）に合格してから、残り19jobを最大5並列。
- 判定（`analyze.py`）：探索と同じ judge（SHA bea219ea…0580）。superior の t は 2.0010。最終の判定＝探索と追試の弱いほう。`superior`／`noninferior` → E1実ZIP7（seed 28206001〜007）、`stop_E1` → 次の案。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`。異常は `live/error.json`／`post_error.json`。
- 回収の停止の見張り：探索で exploration_4 の回収が `lastRunTime` の食い違いで17時間止まったので、凍結外の `tools/recovery_stall_watch.py` で `recovery_error.json` が30分以上続く job を通知させる（コード・判定には関わらない）。
