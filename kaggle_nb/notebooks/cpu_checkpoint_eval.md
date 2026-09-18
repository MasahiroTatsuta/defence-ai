# 次回：保存重みのCPU対戦確認

GPU疎通は保存版30で成功。次は8戦でCPU評価経路・行動時間・メモリを確認する。

- [インポート用Notebook（1MB未満）](../../checkpoints/2026-09-18_cpu-checkpoint/cpu_checkpoint_eval.ipynb)
- [4セル貼付用（約20KB）](../../checkpoints/2026-09-18_cpu-checkpoint/cpu_checkpoint_eval_cells.md)
- [計画・再生成手順](../../experiments/2026-09-18_cpu-checkpoint/plan.md)
- [ローカル検証記録](../../experiments/2026-09-18_cpu-checkpoint/result.md)

生成物はGit対象外。ローカルでは上記リンクから開ける。
**Accelerator None (CPU)、Internet On、既存asrc-simulator-dist Input**で、新規Save & Run All。
Notebook版・貼付版とも、保存版30のNotebook OutputもAdd Inputする。ソースと重みを外出しして約20KB。
旧5.2 MiB版はKaggleのkernel source 1MB上限でSave Versionできないため廃止した。
GitHub Secret・pushは不要。全体3時間の上限と途中保存あり。
実CPU推論は未確認であり、今回の結果で次のGPU学習へ進めるか判断する。
