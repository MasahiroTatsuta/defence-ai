# S3 独立追試720（2026-12-02凍結、土台Q2）

[設計](../2026-12-01_s3-design/design.md) 5章の独立追試。[探索540](../2026-12-01_s3-exploration/result.md)の判定 `superior`（M +.0371、t 2.69、下限+.0093）を受けて行う。

- コード・凍結ZIP（`s3_source.zip`・`s3_helpers.zip`）・`source_manifest.json`・seed binding・helpers は探索dirと同一bytes（release.jsonのSHAで照合）。違うのは `stage.py`（confirmation、60 unit、20job）・`clock.json`（期限12/09 23:59 JST）・README・`plan.json`・`release.json` だけ。seed監査の原本（`s3_seed_audit*`）は探索dirにだけ置く。
- 手元の検査（凍結前、このdirで実行）：test_local（20job、構造の変異10種拒否）、test_projection（Q2・S3が候補ZIPと一致、相手Q2はQ2提出ZIPと同一bytes）、test_tolerance、test_check_local（Q2実記録の変換で合格・違反18種拒否、見込み191.6行/試合）すべて合格。
- カード：20job×36戦＝720戦。seed s_u＝28223001+u、u_u＝28224001+u（探索dirで監査・予約済み）。G＝s_u×{B26,A25}×{赤,青}×{Q2,S3}、H＝{s_u,u_u}×{赤,青}でS3対Q2（相手Q2はQ2提出ZIPをKaggle側で再現）。
- 進め方：先頭job `confirmation_0` の全回収・Host独立検査（規則の全行再計算・例外0、S3の24試合で高度保持の差し替え平均40行以上かつ180秒以降の突破役の高度の中央値10,000m以上）に合格してから、残り19jobを最大5並列。
- 判定（`analyze.py`）：探索と同じ judge（SHA 067d823c…1b97）。superior の t は 2.0010。最終の判定＝探索と追試の弱いほう。`superior`／`noninferior` → S3実ZIP7（seed 28226001〜007）、`stop_S3` → 次の案。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`。異常は `live/error.json`／`post_error.json`。
- 回収の停止の見張り：凍結外の `tools/recovery_stall_watch.py` で `recovery_error.json` が30分以上続く job を通知させる（コード・判定には関わらない）。`lastRunTime` の食い違いで止まったら、原票を `recovered_interrupted_<時刻>` へ退避して同じ版を取り直し、`experiments/2026-11-30_q2-exploration` の `compare_interrupted.py` の型で照合する。
- 空き容量：起動時の確認は12GiB以上（launch.py）。凍結時点の空きは約12.7GiBで、720戦の回収で約0.5GB使う見込み。足りなくなったら起動前で止まる（POSTしない）。
