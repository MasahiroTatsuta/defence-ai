# S1a 独立追試360戦（2026-11-15）

[設計・判定式](design.md)（初回POST前に固定）。[探索240](../2026-11-15_s1-exploration/result.md)で選ばれたS1aをR0と新45 seedで比べる。

- seed 28084001〜28084045 × B26/A25 × Red/Blue × R0/S1a ＝360戦、45job×8戦。先頭job全回収・検査後に残り44jobを最大5並列。再POSTは全体4回まで。
- Agent bytes・Notebookのコード・検査器は探索と同一。違いは `plan.json` / `clock.json` / `analyze.py` と、`verify.py` の組の大きさ（3→2）だけ。
- 判定：`python3 -B analyze.py`。経路A（両色で次工程）／経路B（赤だけ版を次候補）／打ち切り。どの結果でも提出はR0のまま。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了票：`all_cases_completion.json`、異常：`live/error.json` / `live/post_error.json`。
- 検査：`python3 -B test_analyze.py`（模擬データ）。
