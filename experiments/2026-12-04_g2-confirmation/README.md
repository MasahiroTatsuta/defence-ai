# G2H 独立追試720（2026-12-04凍結、土台S3G・候補G2H・速攻型の相手HS3＋HK2、判定J2）

[設計](../2026-12-03_g2-design/design.md) 4章の独立追試。[探索540](../2026-12-04_g2-exploration/result.md)の判定 `superior`（M +.0660、t 2.98、下限+.0207）を受けて行う。

- コード・凍結ZIP（`g2_source.zip`・`g2_helpers.zip`）・`source_manifest.json`・`g2_config.json`・seed binding・helpers は探索dirと同一bytes（cmpで確認、release.jsonのSHAで照合）。違うのは `stage.py`（confirmation、40 unit、20job）・`clock.json`（期限12/10 23:59 JST）・README・`plan.json`・`local_checks.json`・`release.json` だけ。seed監査の原本（`g2_seed_audit*`）は探索dirにだけ置く。
- 手元の検査（凍結前、このdirで実行）：test_projection（5項目）・test_analyze（10項目）合格。
- カード：20job×36戦＝720戦。seed s_u＝28243001+u、u_u＝28244001+u（探索dirで監査・予約済み）。1 unit＝G（{S3G, G2H}×{HS3, HK2, B26, A25}×{赤, 青}）＋H（G2H対S3G×{赤, 青}）。
- 進め方：先頭job `confirmation_0` の全回収・Host独立検査（規則の全行再計算・例外0、候補の試合で G2Hの差し替え平均40行以上かつ180秒以降の守り役の高度の中央値10,000m以上）に合格してから、残り19jobを最大5並列。再試行は2jobまで。
- 判定（`analyze.py`）：探索と同じ judge（SHA 52f4919f…bfe02）。superior の t は 2.0227。最終の判定＝探索と追試の弱いほう。`superior`／`noninferior` → G2H実ZIP7（seed 28246001〜007）、`stop_G2` → 次の案。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`。異常は `live/error.json`／`post_error.json`。
- 回収の停止の見張り：凍結外の `tools/recovery_stall_watch.py`。
- 空き容量：起動時の確認は12GiB以上（launch.py）。凍結時点の空きは約16GiB、720戦の回収で約0.45GB使う見込み。
