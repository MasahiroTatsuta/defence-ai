"""LCR の Host 検査器（verify/lcr_verify.py）の手元検査。新しい対戦0。
LCH 探索（experiments/2026-12-11_lch-exploration）の実記録（LCH の腕の G ブロック、5相手×12試合。Kaggle 上の LCH の行で、Host 検査に合格済み）へ、
この検査の中で独立に書いた HR を当てはめた写しを作り、lcr_verify が受け入れること、改ざんを拒否することを確かめる。
LCH の行を土台にするのは、速攻型の相手では HG が守り役を高度12,000mに保つので、(b) の高い側（自機が10,000m以上）の行が実記録にあるため。
- HR の当てはめ（adapter の段の順）：gate（引き金が働いていて、その時刻が240秒以下）→ (b) e1 に自機の高度を足し、gate で高度10,000m以上なら上限を60km に
  （E2 が0にした相手護衛の航跡で、3次元距離〈この中で位置から計算〉が60km以下なら target を戻し、RC の記録を rc_reference で作り直す）
  → (a) gate で S1 が介入している突破役は、pitch を高度保持の指令（この中で独立に書いた区切り）の番号にする（nn_pitch は HG の高度保持の後の pitch）。
  軌跡は実記録のまま（行動がそのまま続くと仮定した写し）。性能の見積もりではない。
- 原本（LCH の行）は lch_verify で受け入れ、lcr_verify では拒否（hr の記録が無い）。LCR の写しは lch_verify で拒否（e1 の形が違う）。
- 改ざん：gate の反転・gate の期限・gate でない行の60km・e1 の高度・戻した行の上限を30kmと書く・戻した行の RC を元のまま・戻した行の行動の target を0のまま・
  突破役でない行の保持・保持の pitch・保持を落とす・hr_hold の nn_pitch・gate でない行の保持・hr の欠け・hr_hold の欠け、をそれぞれ拒否する。
出力 verify_checks.json。"""
import copy,glob,json,lzma,math,sys
from collections import Counter,defaultdict
from pathlib import Path
from common import HERE,ROOT,save,sha
sys.path.insert(0,str(HERE/'verify'))
import lcr_verify,lch_verify,rc_verify,pd_verify
import rc_reference as rcr
from s1_reference import is_escort_track
LCHX=ROOT/'experiments/2026-12-11_lch-exploration'
OPPS=('HS3','HK2','BMR','B26','A25')
PER_OPP=12
DEADLINE=240.0


def rows_of(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def nn_of(match,legal):
    actors={r['agent'] for r in legal};per=defaultdict(list)
    with lzma.open(match/'calls.jsonl.xz','rt') as f:
        for line in f:
            r=json.loads(line)
            if r.get('kind')=='step' and r.get('agent') in actors:per[r['agent']].append(r)
    k=Counter();rn=[];pm=[]
    for r in legal:
        c=per[r['agent']][k[r['agent']]];k[r['agent']]+=1
        rn.append(rc_verify.nn_own_rnorms(c['input']));pm.append(pd_verify.nn_friend_missiles(c['input']))
    for a,n in k.items():assert n==len(per[a])
    return rn,pm


def indep_command(altitude):
    e=12000.-altitude
    if e>1500.:return 10.
    if e>250.:return 5.
    if e>=-250.:return 0.
    if e>=-1500.:return -5.
    return -10.


def apply_hr(rows):
    out=[];st=Counter()
    for r in rows:
        r=copy.deepcopy(r);a=r['applied_action'];d=r['decision'];inp=r['input'];own=inp['own']
        h=d['hg'];tt=h['trigger_time'];gated=bool(h['active']) and tt is not None and tt<=DEADLINE
        d['hr']=dict(gated=gated,trigger_time=tt,deadline=DEADLINE,reason='trigger not active' if tt is None else 'trigger by the deadline' if gated else 'trigger after the deadline')
        st['gated_rows']+=gated
        me=[f for f in inp['friends'] if f['name']==own];assert len(me)==1;me=me[0];alt=-float(me['p'][2])
        e1=d['e1']
        if str(e1['reason']).startswith('invalid'):
            e1['altitude']=None
        else:
            assert e1['limit']==30000.
            e1['altitude']=alt
            if gated and alt>=10000.:
                e1['limit']=60000.;st['high_rows']+=1
                k=e1['nn_target']
                if e1['applied']:
                    assert e1['escort_track'] and e1['range']>30000. and e1['applied_target']==0==a['target']
                    p=inp['enemies'][k-1][0];rng=math.dist(me['p'],p);assert abs(rng-e1['range'])<=1e-6*rng
                    if rng<=60000.:
                        e1.update(applied=False,applied_target=k,reason='escort within range');a['target']=k
                        rec=d['rc'];assert rec['target']==0 and rec['reason']=='no target'
                        res=rcr.decide(k,rec['nn_threshold'],[(tuple(p),tuple(v)) for p,v in inp['enemies']],rc_verify.MAX_ENEMY,rc_verify.TABLE,is_escort_track)
                        assert not res['applied'] and res['reason']=='escort track'
                        rec.update(target=k,altitude=res['altitude'],escort_track=res['escort_track'],reason=res['reason'],applied_threshold=res['applied_threshold'])
                        a['shotThreshold']=res['applied_threshold'];st['restored']+=1
        pre=a['pitch'];hold=dict(applied=False,nn_pitch=pre,applied_pitch=pre,altitude=None,command_deg=None,reason='not gated')
        if gated:
            hold['altitude']=alt;strikers=d.get('strikers')
            if strikers is None:hold['reason']='no S1 roles'
            elif own not in strikers:hold['reason']='not a striker'
            elif not (d.get('intervenes') is True and d.get('mode') in ('STRIKE','SEARCH')):hold['reason']='S1 not intervening'
            else:
                assert inp.get('own_mws') is False
                cmd=indep_command(alt);want=math.radians(cmd);idx=[i for i,v in enumerate(r['pitch_table']) if abs(v-want)<=1e-9];assert len(idx)==1
                hold.update(applied=True,applied_pitch=idx[0],command_deg=cmd,reason='striker altitude hold');a['pitch']=idx[0]
                st['hold']+=1;st['hold_changed']+=idx[0]!=pre
                if float(inp['t'])>=tt+180.:st['hold_after_trigger_180']+=1
        d['hr_hold']=hold
        out.append(r)
    return out,st


def rejected(what,fn):
    try:fn()
    except lcr_verify.Violation:return 'rejected'
    raise AssertionError('tampering accepted: '+what)


def tamper(cp,orig,rn,pm):
    R=lambda:copy.deepcopy(cp);chk=lambda x:lcr_verify.check_match(x,rn,pm);out={}
    first=lambda pred:next(i for i,r in enumerate(cp) if pred(r))
    gated=lambda r:r['decision']['hr']['gated']
    evaluated=lambda r:not str(r['decision']['e1']['reason']).startswith('invalid')
    i_g=first(lambda r:gated(r) and evaluated(r));i_n=first(lambda r:not gated(r) and evaluated(r))
    x=R();x[i_g]['decision']['hr']['gated']=False;out['gate_flip']=rejected('gate flip',lambda:chk(x))
    x=R();x[i_g]['decision']['hr']['deadline']=250.;out['gate_deadline']=rejected('gate deadline',lambda:chk(x))
    x=R();x[i_n]['decision']['e1']['limit']=60000.;out['high_limit_not_gated']=rejected('60 km outside the gate',lambda:chk(x))
    x=R();x[i_g]['decision']['e1']['altitude']+=1.;out['e1_altitude']=rejected('e1 altitude',lambda:chk(x))
    i=first(lambda r:gated(r) and r['decision']['hr_hold']['reason']=='not a striker' and r['input'].get('own_mws') is False)
    x=R();h=x[i]['decision']['hr_hold'];cmd=indep_command(h['altitude']);idx=[k for k,v in enumerate(x[i]['pitch_table']) if abs(v-math.radians(cmd))<=1e-9][0]
    h.update(applied=True,applied_pitch=idx,command_deg=cmd,reason='striker altitude hold');x[i]['applied_action']['pitch']=idx;out['hold_non_striker']=rejected('hold on a support',lambda:chk(x))
    i=first(lambda r:r['decision']['hr_hold']['applied'] and r['decision']['hr_hold']['applied_pitch']!=r['decision']['hr_hold']['nn_pitch'])
    x=R();h=x[i]['decision']['hr_hold'];h['applied_pitch']=(h['applied_pitch']+1)%len(x[i]['pitch_table']);x[i]['applied_action']['pitch']=h['applied_pitch']
    out['hold_pitch']=rejected('hold pitch',lambda:chk(x))
    x=R();h=x[i]['decision']['hr_hold'];pre=h['nn_pitch'];x[i]['decision']['hr_hold']=dict(applied=False,nn_pitch=pre,applied_pitch=pre,altitude=None,command_deg=None,reason='not gated')
    x[i]['applied_action']['pitch']=pre;out['hold_dropped']=rejected('hold dropped',lambda:chk(x))
    x=R();x[i]['decision']['hr_hold']['nn_pitch']=(x[i]['decision']['hr_hold']['nn_pitch']+1)%len(x[i]['pitch_table']);out['hold_nn_pitch']=rejected('hold nn_pitch',lambda:chk(x))
    j=first(lambda r:not gated(r) and r['input'].get('own_mws') is False and r['decision'].get('strikers') and r['input']['own'] in r['decision']['strikers']
            and r['decision'].get('intervenes') is True)
    x=R();h=x[j]['decision']['hr_hold'];alt=-float([f for f in x[j]['input']['friends'] if f['name']==x[j]['input']['own']][0]['p'][2]);cmd=indep_command(alt)
    idx=[k for k,v in enumerate(x[j]['pitch_table']) if abs(v-math.radians(cmd))<=1e-9][0]
    h.update(applied=True,applied_pitch=idx,command_deg=cmd,altitude=alt,reason='striker altitude hold');x[j]['applied_action']['pitch']=idx
    out['hold_outside_gate']=rejected('hold outside the gate',lambda:chk(x))
    for key in ('hr','hr_hold'):
        x=R();del x[i_g]['decision'][key];out[key+'_missing']=rejected(key+' missing',lambda:chk(x))
    out['lch_rows_as_lcr']=rejected('LCH rows in lcr',lambda:chk(copy.deepcopy(orig)))
    out['lcr_rows_as_lch']=rejected('LCR rows in lch',lambda:lch_verify.check_match(copy.deepcopy(cp),rn,pm))
    return out


def restoration_unit(files):
    """(b) で target を戻す分岐の単独検査。実記録の写しには「高い自機が30〜60kmの相手護衛を狙い、E2 が0にした行」が無いので
    （軌跡は LCH のまま、突破役は低く、高い守り役は自陣側で相手護衛から遠い）、HS3 の原本の gate の行で相手護衛の側にいる機体（x 50〜120km）の
    自機の高度だけを12,000mに書き換えてから HR を当てはめ、相手護衛の特徴を満たす航跡を1本足した合成の行を作り、
    HR の段（lcr_verify.check_hr）と RC の検査器（lch_verify の写しの RC、発射つき）を単独で通す。ほかの段は通さない（合成の航跡で S1 などが変わるため）。"""
    row=None
    for m in files['HS3']:
        for r in rows_of(m/'s1_legal.jsonl.xz'):
            me=[f for f in r['input']['friends'] if f['name']==r['input']['own']][0];h=r['decision']['hg']
            if (h['active'] and h['trigger_time']<=DEADLINE and not str(r['decision']['e1']['reason']).startswith('invalid')
                    and len(r['input']['enemies'])<rc_verify.MAX_ENEMY and 50000.<=me['p'][0]<=120000.):
                r=copy.deepcopy(r);[f for f in r['input']['friends'] if f['name']==r['input']['own']][0]['p'][2]=-12000.
                row=apply_hr([r])[0][0];break
        if row:break
    assert row is not None and row['decision']['e1']['limit']==60000.
    me=[f for f in row['input']['friends'] if f['name']==row['input']['own']][0];alt=-me['p'][2]
    def make(dx,gated=True):
        x=copy.deepcopy(row);inp=x['input'];d=x['decision'];a=x['applied_action']
        p=[me['p'][0]+dx,me['p'][1],-10000.];v=[0.,250.,0.];assert is_escort_track(tuple(p),tuple(v))
        inp['enemies']=list(inp['enemies'])+[[p,v]];k=len(inp['enemies']);rng=math.dist(me['p'],p)
        d['e1']=dict(applied=False,nn_target=k,applied_target=k,range=rng,escort_track=True,reason='escort within range',limit=60000.,altitude=alt)
        a['target']=k;x['launch_flag']=True
        res=rcr.decide(k,d['rc']['nn_threshold'],[(tuple(q),tuple(u)) for q,u in inp['enemies']],rc_verify.MAX_ENEMY,rc_verify.TABLE,is_escort_track)
        d['rc'].update(target=k,altitude=res['altitude'],escort_track=res['escort_track'],reason=res['reason'],applied_threshold=res['applied_threshold'])
        a['shotThreshold']=res['applied_threshold']
        return x,k,rng
    out={}
    near=max(35000.,105000.5-me['p'][0]);far=max(62000.,105000.5-me['p'][0])   # 相手護衛の識別（x 105〜155km）を満たす
    x,k,rng=make(near);assert 30000.<rng<=60000.,rng
    captured={}
    got=lcr_verify.check_hr([x],lambda rows:captured.setdefault('rows',rows))
    e=captured['rows'][0]['decision']['e1'];t=captured['rows'][0]['applied_action']['target']
    assert got['hr_target_restored']==1 and got['hr_restored_launch_rows']==1 and t==0 and 'hr' not in captured['rows'][0]['decision'],got
    assert e==dict(applied=True,nn_target=k,applied_target=0,range=rng,escort_track=True,reason='hold fire on a distant escort track',limit=30000.),e
    rn=[None]*rc_verify.MAX_ENEMY;rn[k-1]=0.0
    rc=lch_verify._copy('RC');rc.l2_verify=lch_verify._Next(lambda rows:{})
    try:rc.check_match([x],'RCL',[rn])
    finally:rc.l2_verify=lch_verify.l2_verify
    out.update(restored_range_m=rng,converted_e1=e,rc_launch_accepted=True)
    def bad(what,y):
        try:lcr_verify.check_hr([y],lambda rows:None)
        except lcr_verify.Violation:return 'rejected'
        raise AssertionError('accepted: '+what)
    y=copy.deepcopy(x);y['decision']['e1']['limit']=30000.;out['restored_with_base_limit']=bad('30 km',y)
    y=copy.deepcopy(x);y['applied_action']['target']=0;out['restored_action_target_zero']=bad('target 0',y)
    y,_,r2=make(far);assert r2>60000.;out['restored_beyond_60km']=bad('beyond 60 km',y)
    y=copy.deepcopy(x);y['decision']['e1']['range']=rng+1000.;out['restored_range']=bad('range',y)
    y=copy.deepcopy(x);y['decision']['e1']['altitude']=9999.;out['restored_altitude']=bad('altitude',y)
    y=copy.deepcopy(x);y['decision']['rc'].update(target=0,altitude=None,escort_track=None,reason='no target')
    rc.l2_verify=lch_verify._Next(lambda rows:{})
    try:
        try:rc.check_match([y],'RCL',[rn]);raise AssertionError('stale rc accepted')
        except lcr_verify.Violation:out['restored_rc_stale']='rejected'
    finally:rc.l2_verify=lch_verify.l2_verify
    return out


def main():
    files=defaultdict(list)
    for m in sorted(glob.glob(str(LCHX/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_LCH_normal'))):
        files[Path(m).name.split('_')[5]].append(Path(m))
    res=dict(matches=0,rows=0);by=defaultdict(list);tampers=None;tot=Counter();alts=[]
    for opp in OPPS:
        assert len(files[opp])>=PER_OPP,(opp,len(files[opp]))
        for m in files[opp][:PER_OPP]:
            orig=rows_of(m/'s1_legal.jsonl.xz');rn,pm=nn_of(m,orig)
            base=lch_verify.check_match(orig,rn,pm)
            cp,st=apply_hr(orig)
            got=lcr_verify.check_match(cp,rn,pm);res['matches']+=1;res['rows']+=len(cp);tot.update(st)
            assert (got['hr_gated_rows'],got['hr_high_limit_rows'],got['hr_target_restored'],got['hr_hold_applied'],got['hr_hold_changed'])==\
                   (st['gated_rows'],st['high_rows'],st['restored'],st['hold'],st['hold_changed']),(m.name,got,st)
            assert len(got['hr_hold_altitudes_after_trigger_180'])==st['hold_after_trigger_180']
            alts+=got['hr_hold_altitudes_after_trigger_180']
            for k in ('rc_records','pd_records','e1_records','e2_records','hg_records','g2_applied','hg_triggered'):
                if k in base:assert got[k]==base[k],(k,m.name)
            by[opp].append(dict(gated=st['gated_rows']>0,hold=st['hold'],restored=st['restored'],high=st['high_rows']))
            if tampers is None and opp in ('HS3','HK2') and st['hold_changed']>0:
                try:tampers=tamper(cp,orig,rn,pm);res['tamper_match']=m.name
                except StopIteration:pass
    assert tampers is not None and all(v=='rejected' for v in tampers.values()),tampers
    unit=restoration_unit(files)
    res.update(tampers=tampers,restoration_unit=unit,totals=dict(tot),per_opponent={o:dict(n=len(by[o]),gated=sum(x['gated'] for x in by[o]),hold_rows=sum(x['hold'] for x in by[o]),
               high_rows=sum(x['high'] for x in by[o]),restored=sum(x['restored'] for x in by[o])) for o in OPPS},
               copy_hold_altitude_median_after_trigger_180=sorted(alts)[len(alts)//2] if alts else None,
               status='passed',lcr_verify_sha256=sha(HERE/'verify/lcr_verify.py'),lch_verify_sha256=sha(HERE/'verify/lch_verify.py'),test_sha256=sha(Path(__file__)),posts=0,
               note='trajectories unchanged (the recorded LCH path; HR(a) does not move the copies up); not a performance estimate')
    assert sha(HERE/'verify/lch_verify.py')==sha(ROOT/'experiments/2026-12-10_lch-source/verify/lch_verify.py')
    save(HERE/'verify_checks.json',res)
    print(json.dumps({k:v for k,v in res.items() if k!='tampers'},ensure_ascii=False)[:1800]);print(tampers)


if __name__=='__main__':main()
