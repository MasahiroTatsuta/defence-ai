"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-12-05_e2-design/design.md 3〜4章）。
独立追試の前段の関門は探索660の判定（analysis.json の verdict が superior か noninferior）。"""
PHASE = 'confirmation'
UNITS = 40
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-05_e2-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-13 23:59'
