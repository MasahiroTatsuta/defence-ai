"""この実行dirの段階。探索と独立追試は同じコードを使い、段階はこのファイルで決まる（experiments/2026-12-11_lcr-design/design.md）。
探索の前段の関門は HG探索660（experiments/2026-12-09_hg-exploration）の判定（analysis.json の verdict が superior か noninferior）。HR の引き金は HG のもの（同一bytes）。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-09_hg-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-13 23:59'
