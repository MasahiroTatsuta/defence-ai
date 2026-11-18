"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-11-18_f1-design/design.md 3-3・3-4）。"""
PHASE = 'exploration'
UNITS = 45
JOBS = UNITS // 3
PREVIOUS = dict(path='experiments/2026-11-18_f1-native/analysis.json', field='verdict', allowed=('explore',))
DEADLINE_JST = '2026-11-20 23:59'
