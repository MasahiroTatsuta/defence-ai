# S1探索240戦（2026-11-15）

[native12合格](../2026-11-14_s1-native/result.md)と同じ仕組み（埋込Agent・計測Notebook・検査）を同一bytesでそのまま使う。変わるのはcardsとseedだけ。

- 新seed 28083001〜28083020（`seed_binding.json`で監査・予約済み）× B26/A25 × Red/Blue × R0/S1a/S1b ＝240戦、20job×12戦。
- 先頭jobの全回収・検査に合格してから残り19jobを最大5並列。300秒無応答の再POSTは全体で2回まで。
- 判定（事前固定）：`analyze.py`（設計3章、Holm補正＋両相手非負＋両色−2SE超）。通過した腕だけ独立追試へ。未達ならS1打ち切り。提出はどちらでもR0のまま。
- 期限：2026-11-19 23:59 JST。GPU0、競技投稿0。
- 起動：`python3 -B control.py`。通知：`wait_event.py`。
