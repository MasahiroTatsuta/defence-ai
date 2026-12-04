"""V2の判定（experiments/2026-12-03_v2-screen/analysis.json）から、G2の土台・候補・速攻型の相手を決めて g2_config.json に書く。
規則は experiments/2026-12-03_g2-design/design.md 3章（2026-12-03 19時、V2の結果を見る前に固定）をそのまま書いたもの。1回だけ実行する。
- route 'guard_helps'      → next_base.guard_arm が S3G なら S3G/G2H、L1 なら L1/L1H。
- route 'guard_no_help'    → B3（S3−Q1、公開と合う相手で）が 'hurts' なら L1/L1H、それ以外は S3G/G2H。
- route 'no_consistent_hunter' → S3G/G2H。相手は HS3・HK2 の両方（較正なし）。
- 速攻型の相手：consistent_hunters（C1〜C3がそろった相手）。無ければ HS3・HK2 の両方。"""
import json
from common import HERE,ROOT,read,save,sha
V2=ROOT/'experiments/2026-12-03_v2-screen'
V2_JUDGE_SHA256='5785b7f20953bff30919d26f8746cd48eb7ad9ef2a0f9530e081a74ba7f37e1a'


def decide(analysis):
    assert analysis['status']=='V2_screen_judged' and analysis['judge']['SHA256']==V2_JUDGE_SHA256
    route=analysis['route'];assert route==analysis['decision']['route']
    good=[h for h in ('HS3','HK2') if h in analysis['consistent_hunters']]
    assert good==list(analysis['consistent_hunters'])
    if route=='guard_helps':
        guard=analysis['decision']['next_base']['guard_arm'];assert guard in ('S3G','L1')
        base=guard;why='V2 route guard_helps: next_base.guard_arm = %s'%guard
    elif route=='guard_no_help':
        v3=analysis['selection']['B3_S3_minus_Q1']['verdict']
        base='L1' if v3=='hurts' else 'S3G';why='V2 route guard_no_help: B3 (S3 - Q1 over consistent hunters) = %s'%v3
    else:
        assert route=='no_consistent_hunter' and not good
        base='S3G';why='V2 route no_consistent_hunter: S3G (the slot-1 S3 lineage); hunters HS3 and HK2 without calibration'
    hunters=good or ['HS3','HK2']
    return dict(status='decided_from_V2',base=base,cand={'S3G':'G2H','L1':'L1H'}[base],hunters=hunters,calibrated=bool(good),
                V2_route=route,why=why,V2_analysis_SHA256=sha(V2/'analysis.json'),rule='experiments/2026-12-03_g2-design/design.md section 3')


def _self_test():
    base=dict(status='V2_screen_judged',judge=dict(SHA256=V2_JUDGE_SHA256))
    def a(route,good,guard=None,v3='unclear'):
        return dict(base,route=route,decision=dict(route=route,next_base=(dict(guard_arm=guard,base={'S3G':'S3','L1':'Q1'}[guard]) if guard else None)),
                    consistent_hunters=good,selection=dict(B3_S3_minus_Q1=dict(verdict=v3)) if good else {})
    sha_backup=globals()['sha'];globals()['sha']=lambda p:'x'
    try:
        r=decide(a('guard_helps',['HS3','HK2'],'S3G'));assert (r['base'],r['cand'],r['hunters'],r['calibrated'])==('S3G','G2H',['HS3','HK2'],True)
        r=decide(a('guard_helps',['HK2'],'L1'));assert (r['base'],r['cand'],r['hunters'])==('L1','L1H',['HK2'])
        r=decide(a('guard_no_help',['HS3'],v3='hurts'));assert (r['base'],r['hunters'])==('L1',['HS3'])
        r=decide(a('guard_no_help',['HS3','HK2'],v3='helps'));assert r['base']=='S3G'
        r=decide(a('guard_no_help',['HS3','HK2'],v3='unclear'));assert r['base']=='S3G'
        r=decide(a('no_consistent_hunter',[]));assert (r['base'],r['hunters'],r['calibrated'])==('S3G',['HS3','HK2'],False)
    finally:globals()['sha']=sha_backup
    print('decide_config self-test passed')


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--self-test']:_self_test()
    else:
        dest=HERE/'g2_config.json';assert not dest.exists(),'g2_config.json is decided once'
        c=decide(read(V2/'analysis.json'));save(dest,c);print(json.dumps(c,ensure_ascii=False))
