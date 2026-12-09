"""この実行dirの段階。探索と独立追試は同じコードを使い、段階はこのファイルで決まる（experiments/2026-12-08_hg-design/design.md 3〜4章）。
探索の前段の関門は、V3（experiments/2026-12-05_v3-screen）の固定の経路が `G2H_collapses` であること（公開の①を土台L2に戻した理由。E2L・EVF・PDL・RCL の土台と同じ）。
nativeの代わりは、HGLのAgent本体・判断の手順（HGより前の段）がKaggleで動いた土台L2と同じで、HGが変えるのは引き金が働いた行の守り役の turn（630秒より前）と pitch だけであることと、
先頭jobのHG規則の全行再計算（verify.py、機体ごとの引き金・早い L1・高度保持）と仕組みの確認 (a)〜(c)。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-05_v3-screen/analysis.json', field='route', allowed=('G2H_collapses',))
DEADLINE_JST = '2026-12-12 23:59'
