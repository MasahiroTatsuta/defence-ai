# EP2の設計と保存軌跡診断

[結果](result.md) / [規則](design.json) / [実対戦の固定計画](validation_plan.json) / [検証](verification.json) / [次の実装](next_steps.md)。

selection_probe.pyは記録されたActor観測だけを読む純粋な関数。Agentへ導入していない。534ce7bで規則を先に保存した後、analyze.pyで全通常A80試合を再計算し、確認点を勝敗と無関係の最小IDで固定した。verify.pyは独立の距離/内積算術で全91,205判断と8確認点を再確認する。Macでシミュレータ/NN/pickleを起動しない。

```bash
.venv/bin/python experiments/2026-10-07_escort-approach-ranking/analyze.py
.venv/bin/python experiments/2026-10-07_escort-approach-ranking/verify.py
```

護衛死亡制御は保存Aに存在しないため、境界fixtureだけで確認した。測定済みライブ条件に変換しない。将来のruntimeでも無変更を検査する。CPU性能はnot_evaluable、Agent/Notebook/監視器は未実装、新規slug未割当・実行中0（今回の新規実行なし）。
