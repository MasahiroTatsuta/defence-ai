"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-11-30_q2-design/design.md 5章）。
独立追試の前段の関門は探索540の判定（analysis.json の verdict が superior か noninferior）。"""
PHASE = 'confirmation'
UNITS = 60
JOBS = UNITS // 3
PREVIOUS = dict(path='experiments/2026-11-30_q2-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-08 23:59'
