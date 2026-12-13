"""この実行dirの段階。探索と独立追試は同じコードを使い、段階はこのファイルで決まる（experiments/2026-12-13_lcd-design/design.md）。
独立追試の前段の関門は LCD探索660（experiments/2026-12-13_lcd-exploration）の判定（analysis.json の verdict が superior か noninferior）。
探索dirとの違いは README の「探索dirとの違い」のとおり。"""
PHASE = 'confirmation'
UNITS = 40
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-13_lcd-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-16 23:59'
