"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-11-26_l2-design/design.md 5章）。
探索の前段の関門はnativeの代わりに、L2候補のローカル検査の合格（local_checks.json）と、先頭jobのL2規則の検査（verify.py）。"""
PHASE = 'exploration'
UNITS = 45
JOBS = UNITS // 3
PREVIOUS = dict(path='experiments/2026-11-27_l2-source/local_checks.json', field='status', allowed=('passed',))
DEADLINE_JST = '2026-12-04 23:59'
