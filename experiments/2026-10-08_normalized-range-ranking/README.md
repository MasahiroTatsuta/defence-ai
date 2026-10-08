# NR1：発射可能標的の射程正規化値順位

[結果と限界](result.md) / [事前固定規則](design.json) / [実対戦の固定計画](validation_plan.json) / [検証](verification.json) / [次の実装](next_steps.md)。

b6051e8で規則・分類・新seed・採用基準を先に保存した。selection_probe.pyは保存された原発射ゲートとraw RNormだけを読む純粋な関数。Agent/Notebook/監視器へ未接続。EP1/EP2/TF系は加えない。

analyze.pyはEP2キャンペーンの通常A全80試合を読み、勝敗と無関係の最小IDで確認点を選ぶ。verify.pyは全94,095判断を別の最小値算術で検算し、全SHA、106変更入力の匿名ラベル/不変性、19境界・異常fixture、全176予定カードと前実験の使用/予約seedとの非重複を確認する。通常A軌跡上の変更機会であって、実発射・性能の測定ではない。

```bash
.venv/bin/python experiments/2026-10-08_normalized-range-ranking/analyze.py
.venv/bin/python experiments/2026-10-08_normalized-range-ranking/verify.py
```

Macで実ASRC/Ray/torch/pickleを使わず、新規対戦・推論・学習・POST・性能追加0。現行Agent/L50/ZIP/no_candidate_selectedを保持する。
