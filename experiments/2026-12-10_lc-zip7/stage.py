"""この実行dirの段階：LC の実ZIP7（design.md）。前段の関門は LC独立追試880（experiments/2026-12-09_lc-confirmation）の最終判定。
最終＝探索と追試の弱いほう（探索 superior M +.068、追試 superior M +.0505）なので、追試の final_label が superior / noninferior であることを確かめる。"""
PHASE = 'actual_ZIP'
UNITS = 0
JOBS = 2
PREVIOUS = dict(path='experiments/2026-12-09_lc-confirmation/analysis.json', field='final_label', allowed=('superior', 'noninferior'))
EXPLORATION = dict(path='experiments/2026-12-08_lc-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-14 23:59'
