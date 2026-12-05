"""RCのHost検査器（verify/rc_verify.py）の手元検査。新しい対戦0。
EVL探索の実記録（L2の腕のGブロックの試合）へ、この検査の中でRCを当てはめた写しを作り、rc_verify が受け入れること、改ざんを拒否することを確かめる。
- RCの判断は rc_reference.decide（最後の target＝記録の applied_action['target']、NN の射撃閾値、記録した航跡、maxEnemyNum 5、R0 の閾値表）。
- 写しでは、RC が当たり、同じ行のNNの入力の標的の RNorm が .3 を超える発射を「撃たなかった」ことにする（launch_flag と last_action_obs の標的の欄を0、
  「撃たない」の欄を1）。それより後の行は実記録のまま（弾の数などは変えない）。
- 改ざん：適用の取り消し・高い標的へ当てる・上限を .2 にする・止めるべき発射を残す・閾値を超えた発射・rc の記録の欠け・項目の追加・
  標的の食い違い・NN の閾値の食い違い・RC 無しの閾値の変更・invalid なのに変える・高度の食い違い・護衛の印・NN の入力の行のずれ・
  射撃間隔の変更（土台の検査）・土台L2の違反（W1の target）・標的の RNorm の欠け・deploy 以外の行を、それぞれ拒否する。
- 実記録の発射（RC を当てる前）はすべて「標的の RNorm ≤ 適用した閾値」を満たす（NN の入力と deploy の行の突き合わせの確認）。
- 当てはめで数えた行（RCが当たる行・射程の条件を変える行・止める発射）は、設計の仕組みの確認（1試合あたり10行以上）の見込みにする
  （NN の行動がそのまま続くと仮定した数）。
- NNの入力の読み方：rc_verify.nn_own_rnorms（Kaggle側の s1_check が使う）が、この検査の読み方（別に書いたもの）と全行で同じ値になること。
出力 verify_checks.json。"""
import base64,copy,glob,json,lzma,math,struct,sys
from collections import Counter,defaultdict
from pathlib import Path
from common import HERE,ROOT,save,sha
sys.path.insert(0,str(HERE/'verify'))
import rc_reference as rc
import rc_verify
from s1_reference import is_escort_track
EVL=ROOT/'experiments/2026-12-05_ev1-exploration'
TABLE=(0.,.1,.2,.3,.4,.5)


def arr(v):
    assert v['@']=='array' and v['dtype'] in ('<f4','float32'),v.get('dtype')
    raw=base64.b64decode(v['data']);n=len(raw)//4
    return v['shape'],struct.unpack('<%df'%n,raw)


def own_rnorms(call):
    """この検査の読み方：obs の friend_enemy_relative（[5,5,6]）と mask（[5,5]）から、自機の行（0）の [2] を相手の欄ごとに。"""
    obs=call['input']['items'][0];assert obs['@']=='dict'
    found={}
    for k,v in obs['items']:
        if k=='friend_enemy_relative':found['x']=arr(v)
        if k=='observation_mask':
            for k2,v2 in v['items']:
                if k2=='friend_enemy_relative':found['m']=arr(v2)
    (a,b,c),vals=found['x'];(ma,mb),mask=found['m'];assert (a,b,c,ma,mb)==(5,5,6,5,5)
    return [float(vals[k*c+2]) if mask[k]>.5 else None for k in range(b)]


def rows_of(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def calls_of(path,actors):
    per=defaultdict(list)
    with lzma.open(path,'rt') as f:
        for line in f:
            r=json.loads(line)
            if r.get('kind')=='step' and r.get('agent') in actors:per[r['agent']].append(r)
    return per


def apply_rc(match):
    """実記録（L2）の行へRCを当てはめた写しと、行ごとの自機の RNorm（照合用）。"""
    legal=rows_of(match/'s1_legal.jsonl.xz');actors={r['agent'] for r in legal}
    calls=calls_of(match/'calls.jsonl.xz',actors);k=Counter();rn_rows=[]
    for r in legal:
        c=calls[r['agent']][k[r['agent']]];k[r['agent']]+=1
        mine=own_rnorms(c);got=rc_verify.nn_own_rnorms(c['input'])
        assert got==mine,(r['input']['t'],got,mine)
        rn_rows.append(mine)
    for a,n in k.items():assert n==len(calls[a]),(match.name,a)
    out=[];stats=Counter()
    for r,rn in zip(legal,rn_rows):
        r=copy.deepcopy(r);a=r['applied_action'];d=r['decision']
        tg=a['target'];nn_th=r['nn_action']['shotThreshold']
        assert a['shotThreshold']==nn_th
        if r['launch_flag']:
            assert 1<=tg and rn[tg-1] is not None and rn[tg-1]<=TABLE[a['shotThreshold']],('real launch above its threshold',match.name,r['input']['t'])
            stats['launch_rows']+=1
        got=rc.decide(tg,nn_th,[(tuple(p),tuple(v)) for p,v in r['input']['enemies']],5,TABLE,is_escort_track)
        d['rc']=dict(applied=got['applied'],nn_threshold=nn_th,applied_threshold=got['applied_threshold'],target=tg,altitude=got['altitude'],
                     escort_track=got['escort_track'],reason=got['reason'])
        a['shotThreshold']=got['applied_threshold']
        if got['applied']:
            stats['applied']+=1;x=rn[tg-1]
            if .3<x<=TABLE[nn_th]:
                stats['blocked_rows']+=1
                if r['launch_flag']:
                    stats['blocked_launches']+=1
                    r['launch_flag']=False;r['last_action_obs'][3+tg]=0.;r['last_action_obs'][3]=1.
        out.append(r)
    return out,rn_rows,stats


def rejects(rows,rn):
    """改ざんの写しを作り、それぞれ rc_verify が拒否することを確かめる。"""
    res={}
    def trial(label,mutate):
        rs=copy.deepcopy(rows);nr=copy.deepcopy(rn)
        if not mutate(rs,nr):res[label]='not applicable';return
        try:rc_verify.check_match(rs,'RCL',nr);res[label]='accepted'
        except AssertionError as e:res[label]='rejected: '+str(e)[:120]
    def first(rs,cond):return next((r for r in rs if cond(r)),None)
    def first_i(rs,cond):return next((i for i,r in enumerate(rs) if cond(r)),None)
    ap=lambda r:r['decision']['rc']['applied']
    def undo_applied(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        p=r['decision']['rc'];p.update(applied=False,applied_threshold=p['nn_threshold'],reason='threshold within the cap');r['applied_action']['shotThreshold']=p['nn_threshold'];return True
    def high_capped(rs,nr):
        r=first(rs,lambda r:r['decision']['rc']['reason']=='high target' and r['decision']['rc']['nn_threshold']>3)
        if r is None:return False
        p=r['decision']['rc'];p.update(applied=True,applied_threshold=3,reason='cap the shot threshold on a low fighter track');r['applied_action']['shotThreshold']=3;return True
    def cap_two(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        r['decision']['rc']['applied_threshold']=2;r['applied_action']['shotThreshold']=2;return True
    def keep_blocked_launch(rs,nr):
        i=first_i(rs,lambda r:ap(r) and not r['launch_flag'])
        while i is not None:
            r=rs[i];x=nr[i][r['applied_action']['target']-1]
            if x is not None and x>.3+1e-4:
                r['launch_flag']=True;return True
            i=next((j for j in range(i+1,len(rs)) if ap(rs[j]) and not rs[j]['launch_flag']),None)
        return False
    def launch_above_threshold(rs,nr):
        i=first_i(rs,lambda r:r['launch_flag'] and not ap(r) and r['decision']['rc']['reason']=='no target')
        if i is None:
            i=first_i(rs,lambda r:r['launch_flag'])
        if i is None:return False
        r=rs[i];tg=r['applied_action']['target'];nr[i][tg-1]=TABLE[r['applied_action']['shotThreshold']]+.01;return True
    def missing(rs,nr):rs[len(rs)//2]['decision'].pop('rc');return True
    def extra_key(rs,nr):rs[0]['decision']['rc']['note']='x';return True
    def target_differs(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        r['decision']['rc']['target']=r['decision']['rc']['target']%5+1;return True
    def nn_threshold_differs(rs,nr):
        r=first(rs,lambda r:not ap(r))
        r['decision']['rc']['nn_threshold']=(r['decision']['rc']['nn_threshold']+1)%6;return True
    def silent_change(rs,nr):
        r=first(rs,lambda r:not ap(r) and r['decision']['rc']['reason']=='high target')
        if r is None:return False
        v=(r['applied_action']['shotThreshold']+1)%6;r['applied_action']['shotThreshold']=v;r['decision']['rc']['applied_threshold']=v;return True
    def invalid_capped(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        r['decision']['rc'].update(applied=False,reason='invalid: test');return True
    def altitude_off(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        r['decision']['rc']['altitude']+=1.;return True
    def escort_flag(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        r['decision']['rc']['escort_track']=True;return True
    def misaligned(rs,nr):nr.pop(len(nr)//2);return True
    def interval_changed(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        r['applied_action']['shotInterval']=(r['applied_action']['shotInterval']+1)%5;return True
    def base_w1(rs,nr):
        r=first(rs,lambda r:r['decision'].get('w1',{}).get('applied'))
        if r is None:return False
        r['applied_action']['target']=r['decision']['w1']['nn_target'];r['decision']['rc']['target']=r['decision']['w1']['nn_target'];return True
    def rn_missing(rs,nr):
        i=first_i(rs,ap)
        if i is None:return False
        nr[i][rs[i]['applied_action']['target']-1]=None;return True
    def control_row(rs,nr):rs[3]['kind']='control';return True
    for label,fn in (('undo applied',undo_applied),('cap a high target',high_capped),('cap to .2',cap_two),('keep a blocked launch',keep_blocked_launch),
                     ('launch above the applied threshold',launch_above_threshold),('missing rc record',missing),('extra record key',extra_key),
                     ('record target differs',target_differs),('nn threshold differs',nn_threshold_differs),('threshold changed without RC',silent_change),
                     ('invalid but capped',invalid_capped),('altitude differs',altitude_off),('escort flag on a capped row',escort_flag),
                     ('NN rows misaligned',misaligned),('shot interval changed',interval_changed),('base W1 target',base_w1),
                     ('target RNorm missing',rn_missing),('non-deploy row',control_row)):
        trial(label,fn)
    return res


def main():
    matches=sorted(Path(p).parent for p in glob.glob(str(EVL/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_L2_normal/s1_legal.jsonl.xz')))
    assert len(matches)>=60,len(matches)
    matches=matches[:80]
    per_opp=defaultdict(list);n_rows=0;totals=Counter();sample=None
    for m in matches:
        rows,rn,stats=apply_rc(m)
        got=rc_verify.check_match(rows,'RCL',rn)
        assert got['rc_applied']==stats['applied'] and got['rc_records']==len(rows) and got['rc_blocked_rows']==stats['blocked_rows'],(m.name,got,stats)
        assert got['rc_invalid']==got['rc_no_snapshot']==got['rc_not_used']==0,(m.name,got)
        assert got['launch_rows_checked']==stats['launch_rows']-stats['blocked_launches'],(m.name,got,stats)
        opp=m.name.split('_')[5];per_opp[opp].append(stats)
        n_rows+=len(rows)
        for k in ('rc_applied','rc_blocked_rows','rc_no_target','rc_outside','rc_escort','rc_high','rc_within','rc_nonfinite','rc_launch_rows','launch_rows_checked'):totals[k]+=got[k]
        totals['blocked_launches']+=stats['blocked_launches']
        high=sum(1 for r in rows if r['decision']['rc']['reason']=='high target' and r['decision']['rc']['nn_threshold']>3)
        if sample is None and stats['applied']>=10 and stats['blocked_launches']>=1 and high>=1:sample=(rows,rn)
    assert sample is not None
    rej=rejects(*sample)
    bad={k:v for k,v in rej.items() if not v.startswith('rejected')}
    assert not bad,bad
    by=lambda key:{k:dict(matches=len(v),mean=sum(s[key] for s in v)/len(v),min=min(s[key] for s in v),max=max(s[key] for s in v)) for k,v in sorted(per_opp.items())}
    applied_by=by('applied')
    out=dict(status='passed',matches=len(matches),rows=n_rows,rc_applied_rows=totals['rc_applied'],rc_rows_per_match=totals['rc_applied']/len(matches),
             rc_rows_per_match_by_opponent=applied_by,
             rc_rows_per_match_mean_over_opponents=sum(v['mean'] for v in applied_by.values())/len(applied_by),
             blocked_rows_per_match_by_opponent=by('blocked_rows'),blocked_launches_per_match_by_opponent=by('blocked_launches'),
             real_launch_rows=sum(s['launch_rows'] for v in per_opp.values() for s in v),totals=dict(totals),rejections=rej,
             note='RC applied to real L2 records (EVL exploration G block) assuming the NN actions continue; blocked launches are real L2 launches the cap would have cancelled',
             source_matches_sha256={m.name:sha(m/'s1_legal.jsonl.xz') for m in matches},
             files_sha256={n:sha(HERE/n) for n in ('test_verify.py','verify/rc_verify.py','verify/rc_reference.py')})
    save(HERE/'verify_checks.json',out);print({k:v for k,v in out.items() if k not in ('source_matches_sha256','files_sha256','rejections')});print({k:v[:70] for k,v in rej.items()})

if __name__=='__main__':main()
