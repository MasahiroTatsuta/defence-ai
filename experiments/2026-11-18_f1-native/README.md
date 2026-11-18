# F1 native10（2026-11-18）

[設計・合否](../2026-11-18_f1-design/design.md) 3-2（初回POST前に固定）。F1と基準S1aを実simulator（Kaggle CPU・v1.2.0）で初めて動かす。性能判定には使わない。

- Agent：`f1_source.zip`（S1aとF1の候補ZIPと同一bytesの、共通agent 2ファイル＋腕ごとのファイル）をNotebookへ埋め込む。新Source kernelのPOSTはしない。作成は `python3 -B build.py`（freeze、実施済み）。
- 相手S1a：提出用ZIP `submissions/learnerr0_s1a_v120_20261115_experimental.zip`（SHA b54bfbec…2943）と同じ手順でKaggle側にZIPを作り、SHA一致を確認してから展開物だけを `OpponentAgent` にする（`opponent_S1a_binding.json`）。
- 計測：S2 native18と同じNotebook構造・同じ検査（全原票SHA、公式制限、NN厳密replay、S1の役）。`helpers/s1_probe.py` は腕の定数を記録し、F1が飛行中の味方の弾を調べた行に照合用の `f1_probe`（匿名化した識別子＝UUID文字列のSHA-256先頭16桁・目標航跡の推定位置・誘導状態）を足す。識別子はAgentの判断に戻さない。`helpers/s1_check.py` は `verify_reference.check_match` でtargetの取り消しを全行再計算する。
- カード：seed 28110001 × F1×{B26,A25,S1a}×{赤,青} ＋ 基準S1a×{B26,A25}×{赤,青} ＝10戦。先頭1戦（F1×相手S1a×赤）→全回収・検査→残り9戦（`plan.json`、`make_plan.py`）。
- seed：`seed_audit.py` で全保持ファイル152,216件とZIP内12,529項目を検査し、F1の218個（native1・探索90・追試120・実ZIP7 7）を衝突なしで予約（`f1_seed_binding.json`）。
- 手元の事前確認：`python3 -B test_projection.py`（腕の組立てと相手S1aのZIP再現）、`python3 -B test_check_local.py`（S2探索の実際のS1aの記録で、Notebook内の検査がS1a・F1変換・違反の3通りを正しく判定）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了票：`all_cases_completion.json`、異常：`live/error.json` / `live/post_error.json`。
- 合否：`python3 -B analyze.py` → `analysis.json`（`explore` / `review_required`）。
