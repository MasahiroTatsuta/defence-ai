"""ev1_verify の検査（Hostのみ、新しい対戦0）。stdlibのみ。
1. L2の実記録（V3の L2×BMR の全32試合と、L2探索〈11/27〉の先頭2jobの L2 の試合〈相手 B26・A25、H の相手 Q1〉）に、
   EV1をこの検査の中で当てはめた行（ev1 の記録を足し、EV1が当たった行は turn と decision['applied_turn'] をEV1の後の値へ）を作り、
   ev1_verify.check_match(·,'EVL') が合格すること、L2の部分の集計が l2_verify.check_match(元の行,'L2',630.0) と完全一致すること、
   EV1の集計が当てはめの数と一致すること。
2. 違反（記録の改変）を必ず拒否すること。境界の受け入れの条件（near_boundary・_consistent）を単体で確かめること。
3. 見込み（判定に使わない）：上の実記録での、EV1が当たった行の1試合平均（相手ごと）。
出力 verify_checks.json。"""
import copy,json,lzma,math,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE/'verify'))
import ev1_verify as ev
import l2_verify
import ev1_reference as ev1
from common import save,sha


def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def matches(run_dir,variants,limit_jobs):
    plan=json.loads((run_dir/'plan.json').read_text());out=[]
    for job in plan['jobs'][:limit_jobs]:
        rep=json.loads((run_dir/'accepted'/(job['id']+'.json')).read_text());root=Path(rep['output_root'])
        for card in job['cards']:
            if card['variant'] in variants:out.append((card,root/'matches'/card['card_id']/'s1_legal.jsonl.xz'))
    return out


def apply_ev1(row):
    """adapter の最後の手順（EV1）を、記録した合法入力（自機MWSの方向・機首の方位・evasion_turnTable）と L2 の後の turn から当てはめる。"""
    d=row['decision'];applied=dict(row['applied_action']);before=applied['turn']
    assert d['applied_turn']==before
    got=ev1.decide(row['mws_directions'],row['body_yaw'],before,row['evasion_turn_table'])
    rec=dict(applied=got['applied'],nn_turn=before,applied_turn=got['applied_turn'],away=got['away'],tracks=got['tracks'],reason=got['reason'])
    nd=dict(d,ev1=rec)
    if rec['applied']:
        applied['turn']=rec['applied_turn'];nd['applied_turn']=rec['applied_turn']
    return dict(row,decision=nd,applied_action=applied),rec['applied'],rec['applied'] and rec['applied_turn']!=before


def expect_violation(label,rs):
    try:ev.check_match(rs,'EVL')
    except ev.Violation as e:return str(e)[:160]
    raise AssertionError('mutation accepted: '+label)


def mutants(evrows):
    """EV1が当たって turn が変わった行 i・自機MWSがあるが前からでない行 j・自機MWSが無い行 k を選んで記録を改変する"""
    i=next(n for n,r in enumerate(evrows) if r['decision']['ev1']['applied'] and r['decision']['ev1']['applied_turn']!=r['decision']['ev1']['nn_turn'])
    j=next(n for n,r in enumerate(evrows) if r['decision']['ev1']['reason']=='missile not from the front' and r['decision']['ev1']['nn_turn'] not in (0,len(r['evasion_turn_table'])-1))
    k=next(n for n,r in enumerate(evrows) if r['decision']['ev1']['reason']=='no own MWS' and r['decision']['ev1']['nn_turn'] not in (0,len(r['evasion_turn_table'])-1))
    out={}
    def edit(n,fn):
        rs=copy.deepcopy(evrows);fn(rs[n]);return rs
    def set_turn(r,t):
        r['applied_action']['turn']=t;r['decision']['applied_turn']=t;r['decision']['ev1']['applied_turn']=t
    def apply_k(r):
        r['decision']['ev1'].update(applied=True,reason=ev.APPLIED_REASON);set_turn(r,0)
    out['EV1 applied without own MWS']=expect_violation('a',edit(k,apply_k))
    def apply_j(r):
        a=r['decision']['ev1']['away'];r['decision']['ev1'].update(applied=True,reason=ev.APPLIED_REASON)
        set_turn(r,0 if a>=0 else len(r['evasion_turn_table'])-1)
    out['EV1 applied to a missile from the side or rear']=expect_violation('b',edit(j,apply_j))
    def skip_i(r):
        b=r['decision']['ev1']['nn_turn'];r['decision']['ev1'].update(applied=False,reason='missile not from the front');set_turn(r,b)
    out['EV1 missing on a front missile']=expect_violation('c',edit(i,skip_i))
    def wrong_side(r):
        t=r['decision']['ev1']['applied_turn'];set_turn(r,len(r['evasion_turn_table'])-1-t)
    out['offset toward the missile (wrong end)']=expect_violation('d',edit(i,wrong_side))
    out['applied turn differs from the ev1 record']=expect_violation('e',edit(i,lambda r:r['applied_action'].update(turn=r['decision']['ev1']['nn_turn'])))
    out['decision applied_turn differs from the ev1 record']=expect_violation('f',edit(i,lambda r:r['decision'].update(applied_turn=r['decision']['ev1']['nn_turn'])))
    out['missing ev1 record']=expect_violation('g',edit(j,lambda r:r['decision'].pop('ev1')))
    out['nn_turn altered (EV1 input is not the L2 output)']=expect_violation('h',edit(j,lambda r:(r['decision']['ev1'].update(nn_turn=(r['decision']['ev1']['nn_turn']+1)%len(r['evasion_turn_table'])),
                                                                                              r['decision']['ev1'].update(applied_turn=r['decision']['ev1']['nn_turn']),
                                                                                              r['applied_action'].update(turn=r['decision']['ev1']['nn_turn']),
                                                                                              r['decision'].update(applied_turn=r['decision']['ev1']['nn_turn']))))
    out['away altered']=expect_violation('i',edit(i,lambda r:r['decision']['ev1'].update(away=r['decision']['ev1']['away']+.01)))
    out['track count altered']=expect_violation('j',edit(i,lambda r:r['decision']['ev1'].update(tracks=r['decision']['ev1']['tracks']+1)))
    out['unknown reason']=expect_violation('k',edit(k,lambda r:r['decision']['ev1'].update(reason='other')))
    out['legal own_mws flag disagrees with the MWS directions']=expect_violation('l',edit(i,lambda r:r['input'].update(own_mws=False)))
    out['target changed on an EV1 row']=expect_violation('m',edit(i,lambda r:r['applied_action'].update(target=(r['applied_action']['target']+1)%6)))
    out['invalid record that still changes the turn']=expect_violation('n',edit(i,lambda r:r['decision']['ev1'].update(reason='invalid: test')))
    out['nn_turn outside the table']=expect_violation('o',edit(k,lambda r:r['decision']['ev1'].update(nn_turn=len(r['evasion_turn_table']))))
    return out


def unit_checks():
    n=0
    front=math.radians(ev1.FRONT_DEG)
    assert ev.near_boundary(front) and ev.near_boundary(-front+1e-10) and ev.near_boundary(0.) and ev.near_boundary(-math.pi) and ev.near_boundary(math.pi-1e-13);n+=1
    assert not ev.near_boundary(None) and not ev.near_boundary(front+1e-6) and not ev.near_boundary(math.radians(170.)) and not ev.near_boundary(math.radians(10.));n+=1
    table=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)]
    good=dict(applied=True,nn_turn=3,applied_turn=10,reason=ev.APPLIED_REASON)
    assert ev._consistent(good,table) and ev._consistent(dict(good,applied_turn=0),table);n+=1
    assert not ev._consistent(dict(good,applied_turn=9),table) and not ev._consistent(dict(good,reason='missile not from the front'),table);n+=1
    kept=dict(applied=False,nn_turn=3,applied_turn=3,reason='missile not from the front')
    assert ev._consistent(kept,table) and not ev._consistent(dict(kept,applied_turn=10),table) and not ev._consistent(dict(kept,reason='no own MWS'),table);n+=1
    try:ev.check_match([],'L2');raise AssertionError
    except ValueError:n+=1
    # 当てはめの単体：機首の真正面（右へ1°）からの誘導弾は away が −179°（左へ背を向ける）なので +45° の端（番号10）、左へ1°なら番号0
    yaw=.3;d=lambda deg:[math.cos(yaw+math.radians(deg)),math.sin(yaw+math.radians(deg)),0.]
    assert ev1.decide([d(1.)],yaw,5,table)['applied_turn']==10 and ev1.decide([d(-1.)],yaw,5,table)['applied_turn']==0;n+=1
    assert ev1.decide([d(50.)],yaw,5,table)['applied'] is False and ev1.decide([d(44.)],yaw,5,table)['applied'] is True;n+=1
    assert ev1.decide([],yaw,5,table)==dict(applied=False,applied_turn=5,away=None,tracks=0,reason='no own MWS');n+=1
    assert ev1.decide([d(90.),d(-90.)],yaw,5,table)['reason']=='degenerate MWS direction';n+=1
    return n


def main():
    cases=[(c,p,'V3') for c,p in matches(ROOT/'experiments/2026-12-05_v3-screen',('L2',),8)]
    cases+=[(c,p,'L2E') for c,p in matches(ROOT/'experiments/2026-11-27_l2-exploration',('L2',),2)]
    assert len(cases)>=50,len(cases)
    summary=dict(matches=0,rows=0,ev1_applied=0,ev1_changed=0,by_opponent={});mut=None
    for card,path,src in cases:
        rs=rows(path);base=l2_verify.check_match(rs,'L2',630.0)
        evrows=[];applied=0;changed=0
        for r in rs:
            nr,a,c=apply_ev1(r);evrows.append(nr);applied+=a;changed+=c
        got=ev.check_match(evrows,'EVL')
        assert {k:got[k] for k in base}==base,card['card_id']   # L2の部分の集計が元と完全一致
        assert got['ev1_records']==len(rs) and got['ev1_applied']==applied and got['ev1_changed']==changed and got['ev1_invalid']==got['ev1_boundary']==got['ev1_other']==0,(card['card_id'],got)
        assert got['ev1_mws_rows']==sum(bool(r['mws_directions']) for r in rs) and got['ev1_no_mws']==len(rs)-got['ev1_mws_rows']
        summary['matches']+=1;summary['rows']+=len(rs);summary['ev1_applied']+=applied;summary['ev1_changed']+=changed
        key=card['opponent'] if card['block'] in ('G','V') else 'H_vs_'+card['opponent']   # V3 のカードは block 'V'
        o=summary['by_opponent'].setdefault(key,dict(matches=0,ev1_applied=0,ev1_changed=0,mws_rows=0,front_episodes=0));o['matches']+=1
        o['ev1_applied']+=applied;o['ev1_changed']+=changed;o['mws_rows']+=got['ev1_mws_rows'];o['front_episodes']+=got['ev1_front_episodes']
        if mut is None and changed>0:mut=mutants(evrows);mut_card=card['card_id']
    assert mut is not None and len(mut)==15,mut
    for o in summary['by_opponent'].values():
        for k in ('ev1_applied','ev1_changed','mws_rows','front_episodes'):o[k+'_per_match']=o[k]/o['matches']
    units=unit_checks()
    checks=dict(status='passed',real_record_transform=summary,mutants_rejected=mut,mutant_card=mut_card,unit_checks=units,
                note='実記録は L2（V3：相手BMR、L2探索：相手B26・A25とHの相手Q1）。速攻型の相手（HS3・HK2）の見込みは調査Bと同じ当てはめで V2 の Q1・E1・L1 の記録から 3.0〜4.6行/試合（design.md 3章）。',
                performance_claimed=False,
                files_sha256={n:sha(HERE/n) for n in ('test_verify.py','verify/ev1_verify.py','verify/ev1_reference.py','verify/l2_verify.py','helpers/ev1_reference.py')})
    save(HERE/'verify_checks.json',checks);print(json.dumps({k:v for k,v in checks.items() if k!='files_sha256'},ensure_ascii=False)[:3000])

if __name__=='__main__':main()
