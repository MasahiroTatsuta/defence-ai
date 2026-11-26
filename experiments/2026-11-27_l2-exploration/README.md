# L2 探索540（2026-11-27凍結、土台Q1）

[設計](../2026-11-26_l2-design/design.md)（2026-11-26固定。judge.py は `../2026-11-26_l2-design/judge.py`、SHA 26fdaac8…3fc8、検査 `test_judge.py` 53項目、`analyze.py` の `JUDGE_SHA256` に記入済み）。[実装](../2026-11-27_l2-source/README.md)の腕 **L2**（L1の旗＋`GUARD_AFTER_S=630.0`）を使う。

- 土台・相手：設計5章どおりQ1。相手HはQ1の提出用ZIP（`learnerr0_q1_v120_20261125`、SHA 5a4cd865…00a1、Q1実ZIP7合格）をKaggle側で同一SHAに再現して使う。
- Agent・計測：L1探索dir（experiments/2026-11-26_l1-exploration）のコードを複製し、腕（L1→L2）と、L2の記録・検査を替えた。
  - `helpers/l2_verify.check_match`：630秒より前は l1 の記録が `keep()` と同じで turn は土台のまま、630秒以降は `l1_reference.decide` と全行照合（L1と同じ許容・境界）。`decision['l2']` と経過時刻の一致。土台Q1の規則は turn をL2の前へ戻した行で `q1_verify` が再計算。
  - 仕組みの確認の値：`l2_active`（630秒以降の最初のフレームに弾のある支援機がいる）、`l2_closing_km`（そのフレームと90秒後以降の最初のフレームの、守りの位置に最も近い弾のある支援機までの距離の差）。
  - `verify.pair_identity`：Gブロックの同じunit・相手・色のQ1とL2で、630秒より前の合法記録の行（input・nn_action・applied_action）が一致すること（全job、食い違えばjobを受理しない）。
- カード：15job×36戦＝540戦。seed s_u＝28191001+u、u_u＝28192001+u（追試 28193001〜060／28194001〜060、実ZIP7 28196001〜007）。216,675ファイル・ZIP内7,990項目で監査・予約済み（`l2_seed_binding.json`）。G＝s_u×{B26,A25}×{赤,青}×{Q1,L2}、H＝{s_u,u_u}×{赤,青}でL2対Q1。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査（規則の全行再計算、例外0、630秒より前の差し替え0、Gの組の切り替え前の一致、守りが働く試合があればそのどれかで差し替え1行以上）に合格してから、残り14jobを最大5並列。期限12/04 23:59 JST。
- 判定（`analyze.py`）：`judge_stage(records,'exploration',mechanism)`。mechanism＝守りが働く試合の数と差し替え行の平均、90秒の戻りの試合数と中央値、630秒より前の差し替えの合計、Gの組の食い違いの合計。補助集計：公式の発射数・命中数、630秒・900秒を越えた試合、守り役の入れ替わり・発射行、Hの同じseedの2色の得点の和がちょうど1.0の組。
- 手元の事前確認（合格）：
  - `test_local.py`：構造の改変10種を拒否。合成の受理票で仕組みの確認2つが働き、差し替え7行・戻り5kmは不成立、Gの組の食い違い・切り替え前の差し替えは判定しない（例外）。
  - `test_check_local.py`（`test_check_local.log`）：Q1探索の実記録をL2へ変換して合格（630秒より前の行と以降の行の両方を検査）。L1探索の実記録（Kaggleで動いたL1 adapter）を、630秒より前の差し替えを戻してL2の形にしたものも合格。違反20種（L2をQ1として検査、突破役・ひもの内側・D2担当・MWS中・守り役でない機体での差し替え、守り役の取り違え、nn_turn・距離の改変、turnの選び違い、l1の記録の欠落、630秒より前の差し替え・記録、l2の記録の欠落・改変、守りの位置20km、627秒・633秒・0秒で切り替えた記録）はすべて不合格。土台Q1の記録に当てた見込みは、守りが働く試合（72試合中15）で27.7行/試合、90秒の戻りは−39.1km（6試合）。
  - `test_tolerance.py`、`test_projection.py`（Q1・L2が候補ZIPと一致、相手Q1は提出用ZIPと同一bytes）。
- 凍結（2026-11-27）：`build.py` → `l2_source.zip`（SHA f7339797…）・`l2_helpers.zip`（SHA f485d712…）→ `make_plan.py` → 上の検査 → `release.json`（全ファイルのSHAを固定、POSTのたびに照合）。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`（`superior`／`noninferior` → 独立追試720、`stop_L2` → 次の案）。異常は `live/error.json`／`post_error.json`。
