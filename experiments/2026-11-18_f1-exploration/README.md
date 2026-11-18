# F1 探索540（2026-11-18）

[設計・判定式](../2026-11-18_f1-design/design.md) 3-3（2026-11-18、初回POST前に固定）。[native10](../2026-11-18_f1-native/README.md) の判定が `explore` のときだけ行う。

- Agent・計測：native10と同じ `f1_source.zip`・`f1_native_helpers.zip`・`source_manifest.json`・`helpers/` をbytesのまま複製（`cmp`で一致を確認）。Notebookの組み立て（`build.py`）もnative10と同じで、出力dirの接頭辞とcell idだけ `f1e` に変えた。相手S1aは提出用ZIP（SHA b54bfbec…2943）をKaggle側で同一bytesに再現して展開したものだけを使う。
- 段階は `stage.py`（`PHASE='exploration'`、45 unit、15job）。独立追試は同じコードを複製し、`stage.py` だけを変える。
- カード（`make_plan.py` → `plan.json`）：15job×36戦＝540戦。unit u（0〜44）は seed s_u＝28111001+u と u_u＝28112001+u（native前に監査・予約済み、`f1_seed_binding.json`）。
  - Gブロック8戦：s_u × {B26, A25} × {赤, 青} × {S1a, F1}
  - Hブロック4戦：{s_u, u_u} × {赤, 青}、F1が相手S1aと対戦
  - job j は unit 3j〜3j+2。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査に合格してから、残り14jobを最大5並列。再試行は2jobまで（設計5章）。1jobのセッション上限は6時間。期限は11/20 23:59 JST（`clock.json`）。
- Host検査（`verify.py`）：native10と同じ全原票SHA・公式制限・NN厳密replay・S1の役・F1の取り消し規則（`verify_reference.check_match`）に加え、`job_structure` でjobの36戦がunitの組と予約seedに一致することを確かめる。
- 判定（`analyze.py`）：受理済みの540戦を `judge.py` の記録形式へ並べて `judge_stage(records, 'exploration')` を呼ぶだけ。`judge.py` のSHAを照合する。命中率は各試合の公式の診断値（Hit数÷発射数）を、数え直して照合してから使う。補助集計（設計3-6）は判定に使わない。
- 手元の事前確認：`python3 -B test_local.py`（カード構造の検査と、合成データでの集計・判定の流れ、不一致の拒否）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了票：`all_cases_completion.json`、異常：`live/error.json` / `live/post_error.json`。
- 分かれ道：`superior` / `noninferior` → 独立追試720へ。`stop_F1` → F1は打ち切り、候補はS1a／R0のまま。
