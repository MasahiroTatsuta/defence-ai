"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-12-05_t1-design/design.md 3〜4章）。
探索の前段の関門は、V3（experiments/2026-12-05_v3-screen）の固定の経路が T1 を探索へ進めるもの（design.md 5章の2つ）であること。
nativeの代わりは、T1のKaggleでの実動作（V3の先頭job以降の全回収・検査で確認済み）と、先頭jobのT1規則の全行再計算（verify.py）。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-05_v3-screen/analysis.json', field='route', allowed=('G2H_collapses_T1_fixes', 'G2H_ok_T1_helps'))
DEADLINE_JST = '2026-12-09 23:59'
