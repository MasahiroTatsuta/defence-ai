"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-12-03_g2-design/design.md 4章）。
探索の前段の関門はnativeの代わりに、G2候補のローカル検査とHost検査器の検査の合格（local_checks.json・verify_checks.json）と、先頭jobのG2H規則の検査（verify.py）。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-03_g2-source/verify_checks.json', field='status', allowed=('passed',))
DEADLINE_JST = '2026-12-08 23:59'
