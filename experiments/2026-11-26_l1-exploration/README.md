# L1 探索540（2026-11-26凍結、土台Q1）

[設計](../2026-11-25_l1-design/design.md)（2026-11-26固定。judge.py は `../2026-11-25_l1-design/judge.py`、SHA 841c2527…86cf、検査 `test_judge.py` 38項目、`analyze.py` の `JUDGE_SHA256` に記入済み）。[実装](../2026-11-26_l1-source/README.md)の腕 **L1**（Q1の提出用ZIPの旗＋`GUARD_STATION=True`）を使う。

- 土台：設計4章どおり、通過した最新の案Q1。相手HはQ1の提出用ZIP（`learnerr0_q1_v120_20261125`、SHA 5a4cd865…00a1、Q1実ZIP7合格）をKaggle側で同一SHAに再現して使う。
- Agent・計測：Q1探索dir（experiments/2026-11-24_q1-exploration）のコードを複製し、腕の組（Q1・L1）、L1の記録・検査（`helpers/l1_verify.check_match`：守り役のturnの全行再計算と、300秒以降の守りの位置への最寄り距離。土台Q1の規則は turn をL1の前へ戻した行で `q1_verify` が再計算。機体基準への変換は `s1_check` が記録した基底で確かめる）、Hの相手（Q1の提出用ZIP）を替えた。
- カード：15job×36戦＝540戦。seed s_u＝28181001+u、u_u＝28182001+u（追試 28183001〜060／28184001〜060、実ZIP7 28186001〜007）。209,819ファイル・ZIP内7,954項目で監査・予約済み（`l1_seed_binding.json`）。G＝s_u×{B26,A25}×{赤,青}×{Q1,L1}、H＝{s_u,u_u}×{赤,青}でL1対Q1。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査（規則の全行再計算、例外0、L1の24試合で差し替えが平均10行以上、300秒以降の守りの位置への最寄り距離の中央値が30km以下）に合格してから、残り14jobを最大5並列。期限12/02 23:59 JST。
- 判定（`analyze.py`）：`judge_stage(records,'exploration',L1の1試合あたりの差し替えの行数,L1の守りの位置への最寄り距離の中央値)`。補助集計：公式の発射数・命中数、900秒以上の試合、守り役の入れ替わり・発射行、守りの位置への距離（両腕）。設計5章の補助集計のうち、負け試合の最後の120〜180秒の集計は記録から後で計算する（判定に使わない）。
- 手元の事前確認（合格）：`test_local.py`（構造の改変10種を拒否、合成の受理票で仕組みの確認2つが働く）、`test_check_local.py`（Q1探索の実記録をL1へ変換して合格。L1をQ1として検査・突破役・ひもの内側・D2担当・MWS中・守り役でない機体での差し替え、守り役の取り違え、nn_turn・距離の改変、turnの選び違い、L1の記録の欠落、守りの位置20kmで作った記録は不合格。見込み150行/試合〈軌跡を変えない反実なので多め〉、土台の300秒以降の距離の中央値107km・30km以内1.1%）、`test_tolerance.py`。
- 凍結（2026-11-26）：`build.py`（frozen）→ `make_plan.py` → `test_projection.py` 合格（Q1・L1が候補ZIPと一致、相手Q1は提出用ZIPと同一bytes）→ `release.json`（全ファイルのSHAを固定、POSTのたびに照合）。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`（`superior`／`noninferior` → 独立追試720、`stop_L1` → 次の案）。異常は `live/error.json`／`post_error.json`。
