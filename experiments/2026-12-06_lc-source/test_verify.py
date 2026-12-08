"""LC の Host検査器（verify/lc_verify.py の連鎖 RC → PD → E2 → L2 と、control の行の evf_verify）の手元検査。新しい対戦0、POST0、通信0。
EVF探索（experiments/2026-12-05_evf-exploration）の実記録（候補 LF＝L2＋EVF の腕のGブロックの試合、deploy の行と control の行の両方がある）へ、
この検査の中で E2 → PD → RC を adapter の段の順に当てはめた写しを作り（LC＝L2＋E2＋EVF＋PD＋RC の記録の形）、次を確かめる。
(1) 受け入れ：lc_verify.check_match(写し,('E2','EVF','PD','RC'),RCの照合用,PDの照合用) が合格し、L2 の部分の集計が
    l2_verify.check_match(元の行,'L2',630.0) と完全一致し、因子ごとの集計（e2_applied・pd_applied・rc_applied）が当てはめの数と一致する。
    control の行は evf_verify.check_match(写しの deploy の行, 実記録の control の行, toward_nose=False) が合格し、実記録の s1_check.json の evf の集計と一致する
    （E2・PD・RC は自機MWSの行の回避を変えないので、EVF の再計算は写しでも同じ）。
(2) 部分集合：選ばない因子の記録がある・選んだ因子の記録が無い写しを拒否し、E2だけ・PDだけ・RCだけ・E2+PD・PD+RC 等の写しはその組で合格する。
(3) 改ざん：各因子の段の改ざん（E2 の取り消し・PD の turn の取り消し・RC の閾値の取り消し・e1/pd/rc の記録の欠け・RC の標的を E2 の前の target にする・
    選んだ因子の名前から RC か E2 を外す・連鎖の戻す順を adapter の段の順〈E2 → PD → RC〉にした検査器）を拒否する。E2 が target を変えた行がある最初の試合で行う。
(4) 見込み（判定に使わない）：写しでの因子ごとの当たった行の1試合平均（仕組みの確認の基準：E2 20・EVF 1.0・PD 5・RC 10）。
当てはめの式は各因子の手元検査（e2-source・pd2-source・rc-source の test_verify.py）と同じもの（ここに写して書く）。
組み合わせで足したのは1つ：E2 が target を0にした行の実記録の発射は、LC では起きないので取り消す（RC の写しの「止める発射」と同じ書き換え）。
出力 verify_checks.json。"""
import base64,copy,json,lzma,math,struct,sys
from collections import Counter,defaultdict
from pathlib import Path
from common import HERE,ROOT,save,sha,read
sys.path.insert(0,str(HERE/'verify'))
import l2_verify,lc_verify,evf_verify,e2_verify,pd_verify,rc_verify
import s3_reference as s3
import pd_reference as pd
import rc_reference as rc
import verify_reference as vr
from s1_reference import is_escort_track
EVF=ROOT/'experiments/2026-12-05_evf-exploration'
LIMIT=30000.0
HN,VN=200000.,20000.
TABLE=(0.,.1,.2,.3,.4,.5)
JOBS=2
ALL=('E2','EVF','PD','RC')


def rows_of(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def calls_of(path,actors):
    per=defaultdict(list)
    with lzma.open(path,'rt') as f:
        for line in f:
            r=json.loads(line)
            if r.get('kind')=='step' and r.get('agent') in actors:per[r['agent']].append(r)
    return per


def nearest(table,relative,original):
    errors=[abs(v-relative) for v in table];low=min(errors);tie=[i for i,d in enumerate(errors) if abs(d-low)<=1e-12]
    return original if original in tie else min(tie)


def matches():
    plan=read(EVF/'plan.json');out=[]
    for job in plan['jobs'][:JOBS]:
        root=Path(read(EVF/'accepted'/(job['id']+'.json'))['output_root'])
        for card in job['cards']:
            if card['block']=='G' and card['variant']=='LF':out.append((card,root/'matches'/card['card_id']))
    return out


def apply_e2(r):
    """e2-source/test_verify.py の apply_e2 と同じ式（s3_reference.decide_escort、上限30km）。"""
    d=r['decision'];inp=r['input'];applied=r['applied_action'];before=applied['target']
    assert d['q1']['applied_target']==before and 'e1' not in d
    me,=[f for f in inp['friends'] if f['name']==inp['own']]
    got=s3.decide_escort(before,d.get('strikers'),tuple(me['p']),[(tuple(p),tuple(v)) for p,v in inp['enemies']],vr.MAX_ENEMY,is_escort_track,LIMIT)
    d['e1']=dict(applied=got['applied'],nn_target=before,applied_target=got['applied_target'],range=got['range'],escort_track=got['escort_track'],reason=got['reason'],limit=LIMIT)
    applied['target']=got['applied_target']
    if got['applied'] and got['applied_target']!=before and r['launch_flag']:
        # E2 が target を0にした行の実記録の発射は、LC では起きない（撃つ相手が無い）。RC の写しの「止める発射」と同じ書き換え（rc-source/test_verify.py）
        r['launch_flag']=False;r['last_action_obs'][3+before]=0.;r['last_action_obs'][3]=1.
    return got['applied']


def apply_pd(legal,nn):
    """pd2-source/test_verify.py の apply_pd と同じ式（撃った機体の決め方・発射済みの数・pd_reference.decide・turn 表の最も近い値）。legal はその場で書き換える。"""
    shooters={};seen_t=set()
    for r,(entries,_) in zip(legal,nn):
        t=r['input']['t'];team=r['team']
        if (team,t) in seen_t:continue
        seen_t.add((team,t));first={}
        for e in entries:
            key=(team,round(t-e['ft'],2))
            if key in shooters:continue
            friends=r['input']['friends']
            if not friends:continue
            first.setdefault(key,[]).append(min(friends,key=lambda f:math.dist(f['p'],e['pos']))['name'])
        for key,names in first.items():shooters[key]=(names[0],len(names)) if len(set(names))==1 else (None,0)
    applied=0
    for r,(entries,truncated) in zip(legal,nn):
        inp=r['input'];d=r['decision'];own=inp['own'];t=inp['t']
        mine=[(e['ft'],e['tpos']) for e in entries if shooters.get((r['team'],round(t-e['ft'],2)),(None,0))[0]==own]
        launched=sum(n for (team,lt),(who,n) in shooters.items() if team==r['team'] and who==own and lt<=t+1e-9)
        me=[f for f in inp['friends'] if f['name']==own];assert len(me)==1
        before=r['applied_action']['turn']
        rec=dict(applied=False,nn_turn=before,applied_turn=before,flight_time=None,target_p=None,bearing=None,reason=None,
                 missiles=[[ft,list(tp)] for ft,tp in mine],launched=launched,total=launched+me[0]['ammo'])
        got=pd.decide(own,tuple(me[0]['p']),[(ft,tuple(tp)) for ft,tp in mine],d.get('strikers'),pd_verify.turn_changed(d),inp.get('own_mws'))
        rec.update(got)
        if got['applied']:
            b=got['bearing'];wanted=[math.cos(b)*x+math.sin(b)*y for x,y in zip(*r['team_basis'])]
            rel=math.atan2(sum(x*y for x,y in zip(wanted,r['body_basis'][1])),sum(x*y for x,y in zip(wanted,r['body_basis'][0])))
            sel=nearest(r['turn_table'],rel,before);rec.update(body_relative_bearing=rel,applied_turn=sel)
            r['applied_action']['turn']=sel;d['applied_turn']=sel;applied+=1
        d['pd']=rec
    return applied


def apply_rc(legal,rn_rows):
    """rc-source/test_verify.py の apply_rc と同じ式（最後の target＝E2 の後の target、rc_reference.decide、止める発射の書き換え）。"""
    stats=Counter()
    for r,rn in zip(legal,rn_rows):
        a=r['applied_action'];d=r['decision'];tg=a['target'];nn_th=r['nn_action']['shotThreshold']
        assert a['shotThreshold']==nn_th
        got=rc.decide(tg,nn_th,[(tuple(p),tuple(v)) for p,v in r['input']['enemies']],5,TABLE,is_escort_track)
        d['rc']=dict(applied=got['applied'],nn_threshold=nn_th,applied_threshold=got['applied_threshold'],target=tg,altitude=got['altitude'],
                     escort_track=got['escort_track'],reason=got['reason'])
        a['shotThreshold']=got['applied_threshold']
        if got['applied']:
            stats['applied']+=1;x=rn[tg-1]
            if x is not None and .3<x<=TABLE[nn_th] and r['launch_flag']:
                stats['blocked_launches']+=1;r['launch_flag']=False;r['last_action_obs'][3+tg]=0.;r['last_action_obs'][3]=1.
    return stats


def compose(match,factors):
    """実記録の LF の deploy の行へ、選んだ因子を adapter の段の順（E2 → PD → RC）に当てはめた写しと、照合用の NN の入力。"""
    legal=rows_of(match/'s1_legal.jsonl.xz');actors={r['agent'] for r in legal}
    calls=calls_of(match/'calls.jsonl.xz',actors);k=Counter();rn=[];nn=[]
    for r in legal:
        c=calls[r['agent']][k[r['agent']]];k[r['agent']]+=1
        rn.append(rc_verify.nn_own_rnorms(c['input']))
        m=pd_verify.nn_friend_missiles(c['input'])
        # pd2-source の写しの読み方（位置つき）は numpy なしの別の読み方。ここでは撃った機体を決めるのに位置が要るので、同じ式で読み直す
        nn.append(nn_entries(c,m))
    for a,n in k.items():assert n==len(calls[a]),(match.name,a)
    orig=copy.deepcopy(legal);counts=Counter()
    if 'E2' in factors:counts['e2']=sum(apply_e2(r) for r in legal)
    if 'PD' in factors:counts['pd']=apply_pd(legal,nn)
    if 'RC' in factors:counts.update({'rc_'+k:v for k,v in apply_rc(legal,rn).items()})
    return orig,legal,rn,[dict(entries=[(e['ft'],e['tpos']) for e in es],truncated=tr) for es,tr in nn],counts


def arr(v):
    assert v['@']=='array' and v['dtype'] in ('<f4','float32'),v.get('dtype')
    raw=base64.b64decode(v['data']);n=len(raw)//4
    return v['shape'],struct.unpack('<%df'%n,raw)


def unpack_arrays(o,want):
    """pd2-source/test_verify.py の unpack_arrays と同じ：obs の want に挙げた配列だけを (shape, values) で返す。"""
    obs=o['items'][0];assert obs['@']=='dict'
    out={}
    for k,v in obs['items']:
        if k in want:out[k]=arr(v)
        if k=='observation_mask':
            for k2,v2 in v['items']:
                if 'mask_'+k2 in want:out['mask_'+k2]=arr(v2)
    return out


def nn_entries(call,host):
    """pd2-source/test_verify.py の nn_entries と同じ読み方（位置つき）。pd_verify.nn_friend_missiles（Kaggle側の s1_check の読み方）と同じ値になること。"""
    a=unpack_arrays(call['input'],{'friend_missile','mask_friend_missile'})
    (n,dim),vals=a['friend_missile'];_,mask=a['mask_friend_missile'];out=[]
    for i in range(n):
        if mask[i]<.5:continue
        v=vals[i*dim:(i+1)*dim]
        out.append(dict(ft=float(v[7])*60.,pos=(float(v[0])*HN,float(v[1])*HN,float(v[2])*VN),tpos=(float(v[12])*HN,float(v[13])*HN,float(v[14])*VN)))
    assert host==dict(entries=[(e['ft'],e['tpos']) for e in out],truncated=len(out)==n),'pd_verify.nn_friend_missiles reads differently'
    return out,len(out)==n


def rejected(label,fn):
    try:fn()
    except (lc_verify.Violation,AssertionError,KeyError,ValueError,TypeError) as e:return '%s: %s'%(type(e).__name__,str(e)[:140])
    raise AssertionError('accepted a tampered copy: '+label)


def tamper(rows,rn,nn):
    """(3)。どれも1試合の写しの1行だけを変える。"""
    out={}
    def first(pred):
        i=next(i for i,r in enumerate(rows) if pred(r));return i
    def chk(rs,chosen=ALL):return lc_verify.check_match(rs,chosen,rn,nn)
    def mod(i,f):
        rs=copy.deepcopy(rows);f(rs[i]);return rs
    i=first(lambda r:r['decision']['e1']['applied'])
    out['E2 undone']=rejected('E2 undone',lambda:chk(mod(i,lambda r:r['applied_action'].update(target=r['decision']['e1']['nn_target']))))
    out['e1 record missing']=rejected('e1 missing',lambda:chk(mod(i,lambda r:r['decision'].pop('e1'))))
    j=first(lambda r:r['decision']['pd']['applied'] and r['decision']['pd']['applied_turn']!=r['decision']['pd']['nn_turn'])
    def undo_pd(r):r['applied_action']['turn']=r['decision']['pd']['nn_turn'];r['decision']['applied_turn']=r['decision']['pd']['nn_turn']
    out['PD turn undone']=rejected('PD undone',lambda:chk(mod(j,undo_pd)))
    out['pd record missing']=rejected('pd missing',lambda:chk(mod(j,lambda r:r['decision'].pop('pd'))))
    k=first(lambda r:r['decision']['rc']['applied'])
    out['RC threshold undone']=rejected('RC undone',lambda:chk(mod(k,lambda r:r['applied_action'].update(shotThreshold=r['decision']['rc']['nn_threshold']))))
    out['rc record missing']=rejected('rc missing',lambda:chk(mod(k,lambda r:r['decision'].pop('rc'))))
    # RC が E2 の前の target を見た（段の順の誤り）：E2 で target が変わった行で、rc の記録の target を E2 の前の値にする
    m=first(lambda r:r['decision']['e1']['applied'] and r['decision']['e1']['nn_target']!=r['decision']['e1']['applied_target'])
    out['RC on the target before E2']=rejected('RC before E2',lambda:chk(mod(m,lambda r:r['decision']['rc'].update(target=r['decision']['e1']['nn_target']))))
    out['chosen without RC']=rejected('chosen without RC',lambda:chk(rows,('E2','EVF','PD')))
    out['chosen without E2']=rejected('chosen without E2',lambda:chk(rows,('EVF','PD','RC')))
    # 連鎖の順を変えた検査器（E2 → PD → RC＝adapter の段と同じ順で戻す）：E2 で target が変わった行では、RC の検査が E2 を戻した後の target を見て、rc の記録の target と食い違う
    saved=lc_verify.CHAIN
    try:
        lc_verify.CHAIN=('E2','PD','RC');lc_verify._COPIES.clear()
        out['chain order E2-PD-RC']=rejected('chain order',lambda:chk(rows))
    finally:lc_verify.CHAIN=saved;lc_verify._COPIES.clear()
    return out


def main():
    ms=matches();assert len(ms)==20*JOBS,len(ms)
    mut=None;mut_match=None;totals=Counter();by_opp=defaultdict(lambda:Counter());evf_same=0;subsets={};per_match=[];sources={}
    for idx,(card,match) in enumerate(ms):
        orig,rows,rn,nn,counts=compose(match,ALL)
        sources[card['card_id']]=sha(match/'s1_legal.jsonl.xz')
        got=lc_verify.check_match(rows,ALL,rn,nn)
        base=l2_verify.check_match(orig,'L2',630.0)
        assert {k:v for k,v in got.items() if k in base}==base,('L2 part differs',card['card_id'])
        assert got['e2_applied']==counts['e2'] and got['pd_applied']==counts['pd'] and got['rc_applied']==counts['rc_applied'],(card['card_id'],{k:got.get(k) for k in ('e2_applied','pd_applied','rc_applied')},counts)
        controls=rows_of(match/'evf_control.jsonl.xz')
        e=evf_verify.check_match([r for r in rows if r.get('kind')=='deploy'],controls,False)
        real=read(match/'s1_check.json')['rules']
        assert {'evf_'+k:v for k,v in e.items() if k not in ('max_dev','max_deploy_dev','max_turn_change_deg')}=={k:v for k,v in real.items() if k.startswith('evf_')},card['card_id']
        evf_same+=1
        row=dict(card=card['card_id'],opponent=card['opponent'],e2=got['e2_applied'],pd=got['pd_applied'],rc=got['rc_applied'],evf_early=e['early_applied'])
        per_match.append(row)
        for f in ('e2','pd','rc','evf_early'):totals[f]+=row[f];by_opp[card['opponent']][f]+=row[f];by_opp[card['opponent']]['matches']+=f=='e2'
        if mut is None and any(r['decision']['e1']['applied'] and r['decision']['e1']['nn_target']!=r['decision']['e1']['applied_target'] for r in rows):
            # 改ざんと部分集合は、E2 が target を変えた行がある最初の試合で（段の順の改ざんにその行が要る）
            mut=tamper(rows,rn,nn);mut_match=card['card_id']
            # (2) 部分集合：その組の写しはその組で合格し、ほかの組では拒否する
            for sub in (('E2',),('PD',),('RC',),('E2','PD'),('PD','RC'),('E2','RC'),()):
                o2,r2,rn2,nn2,_=compose(match,sub)
                lc_verify.check_match(r2,sub,rn2 if 'RC' in sub else None,nn2 if 'PD' in sub else None)
                subsets['+'.join(sub) or 'L2']=dict(accepted=True,rejected_with_all_four=rejected('subset as all four',lambda:lc_verify.check_match(r2,ALL,rn2,nn2)))
            assert lc_verify.check_match(o2,(),None,None)=={k:v for k,v in l2_verify.check_match(o2,'L2',630.0).items()}
    assert mut is not None and len(subsets)==7
    n=len(ms)
    expect={f:totals[f]/n for f in totals}
    res=dict(status='passed',matches=n,source='EVF exploration LF G-block matches of the first %d jobs (real deploy and control rows); E2, PD and RC applied in this check in the adapter order'%JOBS,
             accepted_all_four=n,evf_control_recomputed_equal_to_real=evf_same,l2_part_equal_to_l2_verify=n,
             rows_per_match_expected=expect,mechanism_thresholds=dict(e2=20.0,evf_early=1.0,pd=5.0,rc=10.0),
             rows_per_match_by_opponent={o:{f:c[f]/c['matches'] for f in ('e2','pd','rc','evf_early')} for o,c in sorted(by_opp.items())},
             subsets=subsets,rejections=mut,rejections_match=mut_match,per_match=per_match,source_matches_sha256=sources,
             note='the expected rows assume the NN actions continue after each applied rule (the real LC run will differ); used only as a prospect',
             files_sha256={n:sha(HERE/n) for n in ('test_verify.py','verify/lc_verify.py','verify/evf_verify.py','verify/e2_verify.py','verify/pd_verify.py','verify/rc_verify.py','verify/l2_verify.py')})
    save(HERE/'verify_checks.json',res);print(json.dumps({k:v for k,v in res.items() if k not in ('per_match','source_matches_sha256','files_sha256')},ensure_ascii=False)[:2500])


if __name__=='__main__':main()
