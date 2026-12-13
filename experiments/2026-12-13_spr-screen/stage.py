"""この実行dirの段階（experiments/2026-12-13_spr-design/design.md）。SPR の試験は探索660（30 unit）だけを固定する（追試は時間が許すときに別に決める）。
前段の関門は LCD 探索660（experiments/2026-12-13_lcd-exploration）の判定（analysis.json の verdict が superior か noninferior）：SPR は LCD に SPR の段を足しただけ。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-13_lcd-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-16 12:00'
