"""V3の段階（experiments/2026-12-05_v3-design/design.md 3章）。1 job＝2 unit（16戦）、16 unit・8 job。
前段の関門は、手元の検査（test_projection.py → local_checks.json）の合格と、先頭jobの全回収・Host独立検査（verify.py、規則の全行再計算とT1の行の数を含む）。"""
PHASE = 'screen'
UNITS = 16
JOBS = 8
PREVIOUS = dict(path='experiments/2026-12-05_v3-screen/local_checks.json', field='status', allowed=('passed',))
DEADLINE_JST = '2026-12-07 23:59'
