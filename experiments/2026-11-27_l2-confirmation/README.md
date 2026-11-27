# L2 独立追試720（2026-11-27凍結、土台Q1）

[設計](../2026-11-26_l2-design/design.md) 5章の独立追試。[探索540](../2026-11-27_l2-exploration/result.md)の判定 `noninferior`（M +.0001、下限−.0041）を受けて行う。

- コード・凍結ZIP（`l2_source.zip`・`l2_helpers.zip`）・`source_manifest.json`・seed binding は探索dirと同一bytes（cmpで確認）。違うのは `stage.py`（confirmation、60 unit、20job）・`clock.json`（期限12/06 23:59 JST）・README・`plan.json`・`release.json` だけ。
- カード：20job×36戦＝720戦。seed s_u＝28193001+u、u_u＝28194001+u（探索dirで監査・予約済み）。G＝s_u×{B26,A25}×{赤,青}×{Q1,L2}、H＝{s_u,u_u}×{赤,青}でL2対Q1。
- 進め方：先頭job `confirmation_0` の全回収・Host独立検査に合格してから、残り19jobを最大5並列。Gの組の切り替え前の一致は全jobで検査する。
- 判定（`analyze.py`）：探索と同じ judge（SHA 26fdaac8…3fc8）。最終の判定＝探索と追試の弱いほう（`judge.final_label`）。`superior`／`noninferior` → L2実ZIP7（seed 28196001〜007）、`stop_L2` → 次の案。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`。異常は `live/error.json`／`post_error.json`。
