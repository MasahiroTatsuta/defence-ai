"""この実行dirの段階：LCD の実ZIP7（design.md）。前段の関門は LCD独立追試880（experiments/2026-12-13_lcd-confirmation）の最終判定。
最終＝探索と追試の弱いほう（探索 superior M +.0381）なので、追試の final_label が superior / noninferior であることを確かめる。"""
PHASE = 'actual_ZIP'
UNITS = 0
JOBS = 2
PREVIOUS = dict(path='experiments/2026-12-13_lcd-confirmation/analysis.json', field='final_label', allowed=('superior', 'noninferior'))
EXPLORATION = dict(path='experiments/2026-12-13_lcd-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-17 23:59'
