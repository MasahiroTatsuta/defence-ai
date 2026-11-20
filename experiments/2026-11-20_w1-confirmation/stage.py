"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-11-19_w1-design/design.md 3章）。"""
PHASE = 'confirmation'
UNITS = 60
JOBS = UNITS // 3
PREVIOUS = dict(path='experiments/2026-11-20_w1-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-11-24 23:59'
