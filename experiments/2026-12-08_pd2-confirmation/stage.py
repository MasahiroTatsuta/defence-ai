"""この実行dirの段階。探索と独立追試は同じコードを使い、段階はこのファイルで決まる（PD2：experiments/2026-12-06_pd2-design/design.md。腕・相手・単位・判定・関門は PD の設計 experiments/2026-12-06_pd-design/design.md 3〜5章と同じ）。
独立追試の前段の関門は PD2探索660（experiments/2026-12-06_pd2-exploration）の判定（analysis.json の verdict が superior か noninferior）。
探索dirとの違いは、このファイル・clock.json・README・controller の lock 名（controller_pd2c.lock）と launch.py の枠の譲り（ほかのどの controller にも譲る）・
空き枠の確認の呼び出しを減らす slot_gate（E2C・EVFC と同じ）だけ。"""
PHASE = 'confirmation'
UNITS = 40
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-06_pd2-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-13 23:59'
