"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-12-05_ev1-design/design.md 3〜4章）。
探索の前段の関門は、V3（experiments/2026-12-05_v3-screen）の固定の経路が `G2H_collapses` であること（土台をG2HでなくL2にした理由、design.md 2章）。
nativeの代わりは、EVLのAgent本体・判断の手順（E1以降は旗off）がKaggleで動いた土台L2・T1と同じで、変えたのは自機MWSの行の turn だけであることと、
先頭jobのEV1規則の全行再計算（verify.py）。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-05_v3-screen/analysis.json', field='route', allowed=('G2H_collapses',))
DEADLINE_JST = '2026-12-09 23:59'
