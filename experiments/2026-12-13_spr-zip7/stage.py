"""この実行dirの段階：SPR の実ZIP7（design.md）。SPR は大きく狙う案で、ユーザーの方針（12/13）により性能の判定にかかわらず提出してよい。
そのため前段の関門は性能の判定ではなく、SPR の試験（experiments/2026-12-13_spr-screen）の先頭jobが全回収・Host独立検査に合格し、
仕組みの確認（SPR が Kaggle の native で働き、記録が全行の再計算に合う）を満たしたこと（accepted/exploration_0.json の status）。"""
PHASE = 'actual_ZIP'
UNITS = 0
JOBS = 2
PREVIOUS = dict(path='experiments/2026-12-13_spr-screen/accepted/exploration_0.json', field='status', allowed=('all_raw_independently_verified',))
DEADLINE_JST = '2026-12-17 23:59'
