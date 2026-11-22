"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-11-23_w2-design/design.md 4章）。
探索の前段の関門はnativeの代わりに、W2候補のローカル検査の合格（local_checks.json）と、先頭jobのW2規則の検査（verify.py）。"""
PHASE = 'exploration'
UNITS = 45
JOBS = UNITS // 3
PREVIOUS = dict(path='experiments/2026-11-23_w2-source/local_checks.json', field='status', allowed=('passed',))
DEADLINE_JST = '2026-11-28 23:59'
