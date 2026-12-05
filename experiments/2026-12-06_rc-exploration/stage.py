"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-12-06_rc-design/design.md 3〜4章）。
探索の前段の関門は、V3（experiments/2026-12-05_v3-screen）の固定の経路が `G2H_collapses` であること（公開の①を土台L2に戻した理由。E2L・EVF・PDL の土台と同じ、design.md 1章）。
nativeの代わりは、RCLのAgent本体・判断の手順（RCより前の段）がKaggleで動いた土台L2と同じで、RCが変えるのは低い相手戦闘機を狙う行の射撃閾値だけであることと、
先頭jobのRC規則の全行再計算（verify.py、発射した行の標的の RNorm を NN の入力 friend_enemy_relative と照合）。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-05_v3-screen/analysis.json', field='route', allowed=('G2H_collapses',))
DEADLINE_JST = '2026-12-11 23:59'
