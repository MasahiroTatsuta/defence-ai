"""この実行dirの段階。探索と独立追試は同じコードを使い、段階はこのファイルで決まる（experiments/2026-12-13_lcd-design/design.md）。
探索の前段の関門は LCR 独立追試880（experiments/2026-12-12_lcr-confirmation）の最終の判定（analysis.json の final_label が superior か noninferior）。
LCD は LCR に上昇の遅れを足しただけ（HG の引き金・HR の gate は LCR と同一bytesの判断）。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-12_lcr-confirmation/analysis.json', field='final_label', allowed=('superior', 'noninferior'))
DEADLINE_JST = '2026-12-14 23:59'
