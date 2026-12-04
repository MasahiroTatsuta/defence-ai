"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-12-05_e2-design/design.md 3〜4章）。
探索の前段の関門は、V3（experiments/2026-12-05_v3-screen）の固定の経路が `G2H_collapses` であること（土台をG2HでなくL2にした理由、design.md 1章）。
nativeの代わりは、E2LのAgent本体・判断の手順（E1の段は上限だけが違う）がKaggleで動いた土台L2・E1（上限40km）・EVLと同じで、変えたのは target だけであることと、
先頭jobのE2規則の全行再計算（verify.py）。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-05_v3-screen/analysis.json', field='route', allowed=('G2H_collapses',))
DEADLINE_JST = '2026-12-10 23:59'
