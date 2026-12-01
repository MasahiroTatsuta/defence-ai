"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-12-01_s3-design/design.md 5章）。
探索の前段の関門はnativeの代わりに、S3候補のローカル検査の合格（local_checks.json）と、先頭jobのS3規則の検査（verify.py）。"""
PHASE = 'exploration'
UNITS = 45
JOBS = UNITS // 3
PREVIOUS = dict(path='experiments/2026-12-01_s3-source/local_checks.json', field='status', allowed=('passed',))
DEADLINE_JST = '2026-12-07 23:59'
