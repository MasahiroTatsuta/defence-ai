# S2 探索720（2026-11-17）

[設計・判定式](../2026-11-16_s2-design/design.md) 3-3（2026-11-16、初回POST前に固定）。[native18](../2026-11-17_s2-native/result.md) の判定 `explore_4_arms` により4腕（S2a・S2b・S2c・S2d）で行う。

- Agent・計測：native18と同じ `s2_source.zip`・`s2_native_helpers.zip`・`source_manifest.json`・`helpers/` をbytesのまま複製（`cmp`で一致を確認）。Notebookの組み立て（`build.py`）もnative18と同じで、出力dirの接頭辞とcell idだけ `s2e` に変えた。相手S1aは提出用ZIP（SHA b54bfbec…2943）をKaggle側で同一bytesに再現して展開したものだけを使う。
- カード（`make_plan.py` → `plan.json`）：20job×36戦＝720戦。job j は seed s_j＝28091001+j と u_j＝28092001+j（native前に監査・予約済み、`s2_seed_binding.json`）。
  - Gブロック20戦：s_j × {B26, A25} × {赤, 青} × {S1a, S2a, S2b, S2c, S2d}
  - Hブロック16戦：{s_j, u_j} × {S2a, S2b, S2c, S2d} × {赤, 青}、相手S1a
- 進め方：先頭job `exploration_0` の全回収・Host独立検査に合格してから、残り19jobを最大5並列。再試行は2jobまで（設計4章）。1jobのセッション上限は6時間（native実測：1戦あたり平均約250秒、36戦で約2.5時間）。期限は11/20 23:59 JST（`clock.json`）。
- Host検査（`verify.py`）：native18と同じ全原票SHA・公式制限・NN厳密replay・S2の差し替え規則（`verify_reference.check_match`）に加え、`job_structure` でjobの36戦がG/Hの組と予約seedに一致することを確かめる（`test_verify_structure.py`）。
- 判定（`analyze.py`）：受理済みの720戦を `judge.py` の記録形式へ並べて `judge_exploration(records, arms=('S2a','S2b','S2c','S2d'))` を呼ぶだけ。`judge.py` のSHAを照合する。補助集計（設計3-6）は判定に使わない。`test_analyze.py` は合成の得点で、記録の形式と、欠損・不一致・重複を判定に通さないことを確かめる。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了票：`all_cases_completion.json`、異常：`live/error.json` / `live/post_error.json`。
- 分かれ道（[手順書](../2026-11-16_s2-design/runbook.md) 2章）：`A:<腕>` / `B:<腕>` → 独立追試540へ。`stop_S2` → S2は打ち切り、候補はS1a／R0のまま。
