"""EVF 探索・独立追試で比べる組（experiments/2026-12-05_evf-design/design.md 2章、EVL探索の結果を見る前に固定）。
EVL 探索（experiments/2026-12-05_ev1-exploration）の固定の判定（analysis.json の verdict、EVL の judge が出した値）だけで決める。得点は読まない。
- superior・noninferior → 土台 EVL（EVL の候補ZIP）・候補 EVF（EVL＋EVF）
- stop_EVL → 土台 L2（提出ZIP、公開の①）・候補 LF（L2＋EVF、EV1なし）
探索と独立追試は同じ組を使う（追試の dir も同じ EVL の analysis.json から同じ組を出す）。"""
from common import ROOT,read,sha
EVL_ANALYSIS = 'experiments/2026-12-05_ev1-exploration/analysis.json'
RULE = {'superior': ('EVL', 'EVF'), 'noninferior': ('EVL', 'EVF'), 'stop_EVL': ('L2', 'LF')}
TOWARD_NOSE = {'EVF': True, 'LF': False}   # 候補の EV1 の旗（evf_verify の toward_nose）


def decide():
    a = read(ROOT/EVL_ANALYSIS)
    assert a['status'] == 'analyzed' and a['stage'] == 'exploration', (a.get('status'), a.get('stage'))
    v = a['verdict']
    assert v in RULE, v
    base, cand = RULE[v]
    return dict(base=base, cand=cand, evl_verdict=v, evl_analysis=dict(path=EVL_ANALYSIS, SHA256=sha(ROOT/EVL_ANALYSIS)), toward_nose=TOWARD_NOSE[cand])
