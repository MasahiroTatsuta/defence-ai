"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-11-21_d2-design/design.md 3章）。"""
PHASE = 'confirmation'
UNITS = 60
JOBS = UNITS // 3
PREVIOUS = dict(path='experiments/2026-11-21_d2-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-11-25 23:59'
