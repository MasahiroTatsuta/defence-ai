"""この実行dirの段階：LCR の実ZIP7（design.md）。前段の関門は LCR独立追試880（experiments/2026-12-12_lcr-confirmation）の最終判定。
最終＝探索と追試の弱いほう（探索 noninferior M +.0139、追試 noninferior M +.0133）なので、追試の final_label が superior / noninferior であることを確かめる。"""
PHASE = 'actual_ZIP'
UNITS = 0
JOBS = 2
PREVIOUS = dict(path='experiments/2026-12-12_lcr-confirmation/analysis.json', field='final_label', allowed=('superior', 'noninferior'))
EXPLORATION = dict(path='experiments/2026-12-11_lcr-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-16 23:59'
