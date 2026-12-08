"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-12-06_lc-design/run.md）。
探索の前段の関門は、LC の選び方（experiments/2026-12-06_lc-design/select.py → selection.json）が4因子すべて（E2・EVF・PD・RC）を選んだこと。
nativeの代わりは、LC の Agent本体・判断の手順が Kaggle で動いた土台 L2 と、4因子が変える項目（turn・target・射撃閾値・control の回避の向き）以外で同じであることと、
先頭jobの規則の全行再計算（verify.py、RC・PD は NN の入力と照合、EVF は control の行を evf_verify で再計算）と4因子それぞれの当たった行の基準。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-06_lc-design/selection.json', field='chosen', allowed=(['E2', 'EVF', 'PD', 'RC'],))
DEADLINE_JST = '2026-12-11 23:59'
