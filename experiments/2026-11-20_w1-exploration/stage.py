"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-11-19_w1-design/design.md 3章）。
探索の前段の関門はnativeの代わりに、W1候補のローカル検査の合格（local_checks.json）と、先頭jobのW1規則の検査（verify.py）。"""
PHASE = 'exploration'
UNITS = 45
JOBS = UNITS // 3
PREVIOUS = dict(path='experiments/2026-11-20_w1-source/local_checks.json', field='status', allowed=('passed',))
DEADLINE_JST = '2026-11-22 23:59'
