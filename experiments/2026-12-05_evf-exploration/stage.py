"""この実行dirの段階。探索と独立追試は同じコードを使い、このファイルだけが違う（experiments/2026-12-05_evf-design/design.md 2〜4章）。
探索の前段の関門は、EVL探索（experiments/2026-12-05_ev1-exploration）の固定の判定が出ていること。比べる組はその判定で決まる（pair.py）。
nativeの代わりは、EVF・LFのAgentの deploy の手順がKaggleで動いたEVL・L2と同じで、足したのは control の hook だけであることと、
先頭jobの全行再計算（deploy の行は土台と同じ検査器、control の行は evf_verify、verify.py）。"""
PHASE = 'exploration'
UNITS = 30
JOBS = UNITS // 2
PREVIOUS = dict(path='experiments/2026-12-05_ev1-exploration/analysis.json', field='verdict', allowed=('superior', 'noninferior', 'stop_EVL'))
DEADLINE_JST = '2026-12-10 23:59'
