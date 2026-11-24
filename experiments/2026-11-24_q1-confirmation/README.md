# Q1 独立追試720（2026-11-25準備、土台W2）

[設計](../2026-11-24_q1-design/design.md)（2026-11-24固定。judge.py は `../2026-11-24_q1-design/judge.py`、SHA 9af41679…2c43、`analyze.py` の `JUDGE_SHA256` に記入済み）。[実装](../2026-11-24_q1-source/README.md)の腕 Q1（W2D＋`SUPPORT_CLOSING_DISCIPLINE=True`）と土台W2。相手HはW2の提出用ZIP（SHA dd6683f4…05ec）。

## 独立追試としての違い
探索540の判定 `noninferior`（[結果](../2026-11-24_q1-exploration/result.md)）を受けて行う。探索dirと同じコード・同じ `q1_source.zip`・`q1_helpers.zip`・`source_manifest.json`・`q1_seed_binding.json`（bytes一致を `cmp` で確認、46ファイル）。違うのは次の4つだけ。
- `stage.py`：`PHASE='confirmation'`、60 unit、20job。
- `clock.json`：期限 12/01 23:59 JST。
- `README.md`。
- `plan.json`：seed s_u＝28173001+u、u_u＝28174001+u（予約済み）。

## 進め方
- 先頭job `confirmation_0` を全回収し、Host独立検査に合格してから残り19jobを最大5並列で進める。検査の中身は探索と同じ（規則の全行再計算、例外0、Q1の24試合で平均15行/試合以上）。
- 判定は `judge_stage(records,'confirmation',…)`（superior は t≥2.0010）と、探索との弱いほうの `final_label`。
- 分かれ道：最終 `superior`／`noninferior` → 実ZIP7（seed 28176001〜007）。`stop_Q1` → 次の案。

## 手元の事前確認（合格）
- `test_local.py`：構造の改変10種を拒否。
- `test_tolerance.py`。
- `test_projection.py`：W2・Q1が候補ZIPと一致。相手W2は提出用ZIPと同一bytes。
- `test_check_local.py`：違反8種を拒否。

## 実行・再開
- `release.json` で全ファイルのSHAを固定し、POSTのたびに照合する。
- 実行は `python3 -B control.py`。POST済みのjobは再POSTしない。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py`。異常は `live/error.json`／`post_error.json`。
