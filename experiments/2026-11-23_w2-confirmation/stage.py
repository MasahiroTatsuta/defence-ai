"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-11-23_w2-design/design.md 4章）。"""
PHASE = 'confirmation'
UNITS = 60
JOBS = UNITS // 3
PREVIOUS = dict(path='experiments/2026-11-23_w2-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-11-30 23:59'
