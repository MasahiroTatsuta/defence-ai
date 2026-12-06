"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（PD2：experiments/2026-12-06_pd2-design/design.md。腕・相手・単位・判定・関門は PD の設計 experiments/2026-12-06_pd-design/design.md 3〜4章と同じ）。
探索の前段の関門は、V3（experiments/2026-12-05_v3-screen）の固定の経路が `G2H_collapses` であること（公開の①を土台L2に戻した理由。E2L・EVF の土台と同じ、design.md 1章）。
nativeの代わりは、PDLのAgent本体・判断の手順（PDより前の段）がKaggleで動いた土台L2と同じで、PDが変えるのは自機MWSの無い支援機の行の turn だけであることと、
先頭jobのPD規則の全行再計算（verify.py、NNの入力 friend_missile との照合つき）。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-05_v3-screen/analysis.json', field='route', allowed=('G2H_collapses',))
DEADLINE_JST = '2026-12-12 23:59'
