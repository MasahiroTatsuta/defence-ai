# F1 独立追試720（2026-11-18準備）

[設計・判定式](../2026-11-18_f1-design/design.md) 3-4（2026-11-18、初回POST前に固定）。[探索540](../2026-11-18_f1-exploration/README.md) の判定が `superior` か `noninferior` のときだけ行う。探索の標本は合算しない。

- Agent・計測：native10と同じ `f1_source.zip`・`f1_native_helpers.zip`・`source_manifest.json`・`helpers/` をbytesのまま複製（`cmp`で一致を確認）。Notebookの組み立て（`build.py`）もnative10と同じで、出力dirの接頭辞とcell idだけ `f1c` に変えた。相手S1aは提出用ZIP（SHA b54bfbec…2943）をKaggle側で同一bytesに再現して展開したものだけを使う。
- 段階は `stage.py`（`PHASE='confirmation'`、60 unit、20job）。探索と同じコードで、`stage.py` だけが違う。
- カード（`make_plan.py` → `plan.json`）：20job×36戦＝720戦。unit u（0〜59）は seed s_u＝28113001+u と u_u＝28114001+u（native前に監査・予約済み、`f1_seed_binding.json`）。
  - Gブロック8戦：s_u × {B26, A25} × {赤, 青} × {S1a, F1}
  - Hブロック4戦：{s_u, u_u} × {赤, 青}、F1が相手S1aと対戦
  - job j は unit 3j〜3j+2。
- 進め方：先頭job `confirmation_0` の全回収・Host独立検査に合格してから、残り19jobを最大5並列。再試行は2jobまで（設計5章）。1jobのセッション上限は6時間。期限は11/22 23:59 JST（`clock.json`）。
- Host検査（`verify.py`）：native10と同じ全原票SHA・公式制限・NN厳密replay・S1の役・F1の取り消し規則（`verify_reference.check_match`）に加え、`job_structure` でjobの36戦がunitの組と予約seedに一致することを確かめる。
- 判定（`analyze.py`）：受理済みの720戦を `judge.py` の記録形式へ並べて `judge_stage(records, 'confirmation')` を呼び、最終の判定＝探索と追試の弱いほう（`final_label`）を出す。`judge.py` のSHAを照合する。命中率は各試合の公式の診断値（Hit数÷発射数）を、数え直して照合してから使う。補助集計（設計3-6）は判定に使わない。
- 手元の事前確認：`python3 -B test_local.py`（カード構造の検査と、合成データでの集計・判定の流れ、不一致の拒否）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了票：`all_cases_completion.json`、異常：`live/error.json` / `live/post_error.json`。
- 分かれ道（`final_label`）：`superior` / `noninferior` → 実ZIP7へ（合格後に2枠の提案）。`stop_F1` → F1は打ち切り、候補はS1a／R0のまま。
