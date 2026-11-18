# P1 独立追試720（2026-11-19準備）

[設計・判定式](../2026-11-19_p1-design/design.md) 3-4（2026-11-19、探索の初回POST前に固定）。[探索540](../2026-11-19_p1-exploration/README.md) の判定が `superior` / `noninferior` のときだけ行う。探索dirと同じコード・同じ `p1_source.zip`・`p1_helpers.zip`・`source_manifest.json`・`p1_seed_binding.json`（bytes一致）で、`stage.py`（`PHASE='confirmation'`、60 unit、20job）と `clock.json`（11/23 23:59 JST）だけが違う。plan・releaseは探索の判定後に作る。

- Agent・計測：F1探索dir（experiments/2026-11-18_f1-exploration）のコードを複製し、腕の組（S1a・P1）とP1の記録・検査だけを変えた。`python3 -B build.py` でP1と基準S1aのAgent bytesを `p1_source.zip`、計測helpersを `p1_helpers.zip` に固定（`source_manifest.json`）。相手S1aは提出用ZIP（SHA b54bfbec…2943）をKaggle側で同一bytesに再現して展開したものだけを使う。
- カード（`make_plan.py` → `plan.json`）：20job×36戦＝720戦。unit u（0〜59）は seed s_u＝28123001+u と u_u＝28124001+u（POST前に監査・予約済み、`p1_seed_binding.json`、全159,302ファイル・ZIP内12,599項目で衝突なし）。
  - Gブロック8戦：s_u × {B26, A25} × {赤, 青} × {S1a, P1}
  - Hブロック4戦：{s_u, u_u} × {赤, 青}、P1が相手S1aと対戦
- 進め方：先頭job `confirmation_0` の全回収・Host独立検査に合格してから、残り19jobを最大5並列。再試行は2jobまで。期限は11/23 23:59 JST（`clock.json`）。
- Host検査（`verify.py`）：F1と同じ全原票SHA・公式制限・NN厳密replay・S1の役に加え、P1の差し替え規則（`helpers/verify_reference.check_match`、支援機のturn変換は `helpers/s1_check.py`）、P1の評価の例外0、先頭jobでは差し替え5行以上。
- 判定（`analyze.py`）：受理済みの720戦を `judge.py`（SHAを照合）へ渡して `judge_stage(records, 'confirmation', P1の1試合あたりの差し替え行数)` と、探索との弱いほう `final_label`。補助集計は判定に使わない。
- 手元の事前確認：`python3 -B test_local.py`（カード構造・合成データでの集計）、`python3 -B test_check_local.py`（F1探索のS1aの実記録でNotebook内の検査がS1a・P1変換・6種類の違反を正しく判定）、`python3 -B test_projection.py`（腕の組立てと相手S1aのZIP再現）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了票：`all_cases_completion.json`、異常：`live/error.json` / `live/post_error.json`。
- 分かれ道：最終 `superior` / `noninferior` → 実ZIP7へ。`stop_P1` → P1は打ち切り、候補はS1a／R0のまま、次の案へ。
