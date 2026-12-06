"""この実行dirの段階。探索と独立追試は同じコードを使い、段階はこのファイルで決まる（experiments/2026-12-05_evf-design/design.md 2〜4章）。
独立追試の前段の関門は EVF探索660（experiments/2026-12-05_evf-exploration）の判定（analysis.json の verdict が superior か noninferior）。
組（土台 L2・候補 LF）は探索の freeze で固定した pair.json（同一bytes）。探索dirとの違いは、このファイル・clock.json・README・
controller の lock 名（controller_evfc.lock）と launch.py の枠の譲り（ほかのどの controller にも譲る）だけ。"""
PHASE = 'confirmation'
UNITS = 40
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-05_evf-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-13 23:59'
