"""V2の段階（experiments/2026-12-03_v2-design/design.md 3章）。1 unit＝1 job（28戦）、12 unit。
前段の関門は、手元の検査（test_projection.py → local_checks.json）の合格と、先頭jobの全回収・Host独立検査（verify.py）。"""
PHASE = 'screen'
UNITS = 12
JOBS = UNITS
PREVIOUS = dict(path='experiments/2026-12-03_v2-screen/local_checks.json', field='status', allowed=('passed',))
DEADLINE_JST = '2026-12-06 23:59'
