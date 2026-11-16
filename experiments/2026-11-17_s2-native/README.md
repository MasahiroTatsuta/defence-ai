# S2 native18（2026-11-17）

[設計・合否](../2026-11-16_s2-design/design.md) 3-2（初回POST前に固定）。S2a〜S2dと基準S1aを実simulator（Kaggle CPU・v1.2.0）で初めて動かす。性能判定には使わない。

- Agent：`s2_source.zip`（S1aとS2a〜S2dの候補ZIPと同一bytesの、共通agent 2ファイル＋腕ごとのファイル）をNotebookへ埋め込む。新Source kernelのPOSTはしない。作成は `python3 -B build.py`（freeze）。
- 相手S1a：提出用ZIP `submissions/learnerr0_s1a_v120_20261115_experimental.zip`（SHA b54bfbec…2943）と同じ手順でKaggle側にZIPを作り、SHA一致を確認してから展開物だけを `OpponentAgent` にする（`opponent_S1a_binding.json`）。
- 計測：S1a実ZIP7と同じNotebook構造・同じ検査（全原票SHA、公式制限、NN厳密replay）。`helpers/s1_probe.py` は腕の定数と `pitch_table` を記録、`helpers/s1_check.py` は `verify_reference.check_match` でturn以外の差し替え（pitch・射撃3項目）を全行再計算する。
- カード：seed 28090001 × {S2a,S2b,S2c,S2d}×{B26,S1a}×{赤,青} ＋ 基準S1a×B26×{赤,青} ＝18戦。先頭1戦（S2b×相手S1a×赤）→全回収・検査→残り17戦（`plan.json`、`make_plan.py`）。
- seed：`seed_audit.py` で全保持ファイルとZIP内を検査し、S2の138個（native1・探索40・追試90・実ZIP7 7）を予約（`s2_seed_binding.json`）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了票：`all_cases_completion.json`、異常：`live/error.json` / `live/post_error.json`。
- 合否と前提の確認：`python3 -B analyze.py` → `analysis.json`（`explore_4_arms` / `explore_S2d_only` / `review_required`）。
