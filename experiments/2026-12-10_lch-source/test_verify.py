"""LCH の Host 検査器（verify/lch_verify.py）の手元検査。新しい対戦0。
LC 独立追試（experiments/2026-12-09_lc-confirmation）の実記録（LC の腕の G ブロック、5相手×12試合）へ、この検査の中で HG を当てはめた写しを作り、
lch_verify が受け入れること、改ざんを拒否することを確かめる。
- 当てはめ（adapter の段の順）：引き金（この検査の中で独立に書いた規則。hg_reference と全行一致も確かめる）→ 働いている630秒より前の行で L1 を評価
  （当たれば turn を守りの位置の方位へ）→ 働いている行で守り役の高度保持（g2_reference）→ PD を pd_reference で再計算
  （L1 が turn を変えた行は「ほかの規則が turn を変えた」で当たらない。PD が当たらなくなった行は turn を L1 の値に）。E2・RC・EVF は変えない。
  軌跡は実記録のまま（NN の行動がそのまま続くと仮定した写し）。
- 原本（LC）は lc_verify で受け入れ、lch_verify では拒否（hg の記録が無い）。
- 改ざん：引き金の時刻・働きの印・g2 の pitch・働いていない行の g2・早い行の l1 の守り役・早い行の l1 の turn だけ戻す・hg の欠け・
  L1 の後に PD を当てたまま・rc の欠け・e1 の欠け・pd の欠け・LC の腕に hg を入れて lc_verify へ、をそれぞれ拒否する。
出力 verify_checks.json。"""
import copy,glob,json,lzma,math,statistics,sys
from collections import Counter,defaultdict
from pathlib import Path
from common import HERE,ROOT,save,sha
sys.path.insert(0,str(HERE/'verify'))
import hg_reference as hg
import hg_verify,lc_verify,lch_verify,pd_verify,rc_verify
import l1_reference as l1
import g2_reference as g2
import pd_reference as pdr
LCC=ROOT/'experiments/2026-12-09_lc-confirmation'
OPPS=('HS3','HK2','BMR','B26','A25')
PER_OPP=12
LC4=('E2','EVF','PD','RC')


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


def indep_trigger(rows):
    st={};out=[]
    for r in rows:
        own=r['input']['own'];s=st.setdefault(own,dict(h=None,l=None,trig=None));t=float(r['input']['t'])
        hi=lo=0
        for p,v in r['input']['enemies']:
            if not all(math.isfinite(float(x)) for x in (*p,*v)):continue
            if 105000.<=p[0]<=155000. and abs(-p[2]-10000.)<=500. and 180.<=math.hypot(v[0],v[1])<=330.:continue
            if -p[2]>=10500. and math.sqrt(sum(float(x)**2 for x in v))>=400.:hi+=1
            elif -p[2]<6000.:lo+=1
        if s['trig'] is None:
            if s['h'] is None and hi>=1:s['h']=t
            if s['l'] is None and lo>=2:s['l']=t
            if s['h'] is not None and s['l'] is not None and t<=300.:s['trig']=t
        out.append(dict(active=s['trig'] is not None,trigger_time=s['trig'],high_time=s['h'],low_time=s['l'],high=hi,low=lo))
    return out


def nearest(table,relative,original):
    errors=[abs(v-relative) for v in table];low=min(errors);tie=[i for i,d in enumerate(errors) if abs(d-low)<=1e-12]
    return original if original in tie else min(tie)


def apply_hg(rows):
    trig=indep_trigger(rows);assert hg_verify.replay(rows)==trig,'hg_reference differs from the independent trigger'
    out=[];st=Counter()
    for r,h in zip(rows,trig):
        r=copy.deepcopy(r);a=r['applied_action'];d=r['decision'];inp=r['input'];t=float(inp['t']);own=inp['own']
        d['hg']=dict(h,reason='evaluated')
        if h['active']:
            st['active_rows']+=1
            rec=d['l1']
            if t<630.:
                assert rec['reason']=='before the switch time'
                base=rec['nn_turn']
                p1=d.get('p1');assigned=None if p1 is None or str(p1.get('reason')).startswith('invalid') else bool(p1['applied'])
                got=l1.decide(own,[(f['name'],tuple(f['p']),f['ammo']) for f in inp['friends']],tuple(inp['escort']['p']),d.get('strikers'),assigned,inp.get('own_mws'))
                rec=dict(got,nn_turn=base,applied_turn=base)
                if got['applied']:
                    b=got['bearing'];wanted=[math.cos(b)*x+math.sin(b)*y for x,y in zip(*r['team_basis'])]
                    body=math.atan2(sum(x*y for x,y in zip(wanted,r['body_basis'][1])),sum(x*y for x,y in zip(wanted,r['body_basis'][0])))
                    sel=nearest(r['turn_table'],body,base);rec.update(body_relative_bearing=body,applied_turn=sel)
                    st['early_l1_applied']+=1
                d['l1']=rec
                after=rec['applied_turn']
                # PD をこの行の新しい l1 で再計算（adapter と同じく、L1 の後の turn から）
                pd0=d['pd'];changed=pd_verify.turn_changed(d)
                if changed or after!=base:
                    me=[f for f in inp['friends'] if f['name']==own][0]
                    if pd0['missiles'] is None:
                        new=dict(pd0,nn_turn=after,applied_turn=after)
                    else:
                        res=pdr.decide(own,tuple(me['p']),[tuple((m[0],tuple(m[1]))) for m in pd0['missiles']],d.get('strikers'),changed,inp.get('own_mws'))
                        assert not res['applied']
                        new={k:v for k,v in pd0.items() if k!='body_relative_bearing'};new.update(res,nn_turn=after,applied_turn=after)
                    st['pd_dropped']+=bool(pd0['applied']);d['pd']=new
                    a['turn']=after;d['applied_turn']=after
            guard=None if str(rec.get('reason')).startswith('invalid') else rec.get('guard')
            me=[f for f in inp['friends'] if f['name']==own];alt=-float(me[0]['p'][2])
            nn_pitch=r['nn_action']['pitch'];assert a['pitch']==nn_pitch
            got=g2.decide_hold(own,nn_pitch,guard,inp.get('own_mws'),alt,r['pitch_table'])
            d['g2']=dict(got,nn_pitch=nn_pitch,guard=guard,altitude=alt);a['pitch']=got['applied_pitch'];st['hold_rows']+=bool(got['applied'])
        out.append(r)
    return out,st,any(h['active'] for h in trig)


def rejected(what,fn):
    try:fn()
    except (lch_verify.Violation,hg_verify.Violation):return 'rejected'
    raise AssertionError('tampering accepted: '+what)


def tamper(cp,orig,rn,pm):
    R=lambda:copy.deepcopy(cp);chk=lambda x:lch_verify.check_match(x,rn,pm);out={}
    act=lambda r:r['decision']['hg']['active']
    first=lambda pred:next(i for i,r in enumerate(cp) if pred(r))
    i_act=first(act);i_in=first(lambda r:not act(r))
    x=R();x[i_act]['decision']['hg']['trigger_time']+=1.;out['trigger_time']=rejected('trigger time',lambda:chk(x))
    x=R();x[i_act]['decision']['hg']['active']=False;out['active_flip']=rejected('active flip',lambda:chk(x))
    i=first(lambda r:act(r) and r['decision']['g2']['applied'])
    x=R();g=x[i]['decision']['g2'];g['applied_pitch']=(g['applied_pitch']+1)%len(x[i]['pitch_table']);x[i]['applied_action']['pitch']=g['applied_pitch'];out['g2_pitch']=rejected('g2 pitch',lambda:chk(x))
    x=R();p=x[i_in]['nn_action']['pitch'];x[i_in]['decision']['g2']=dict(applied=False,nn_pitch=p,applied_pitch=p,guard=None,altitude=None,command_deg=None,reason='no guard');out['g2_on_inactive']=rejected('g2 inactive',lambda:chk(x))
    i=first(lambda r:act(r) and r['input']['t']<630. and r['decision']['l1']['guard'] is not None)
    x=R();x[i]['decision']['l1']['guard']='nobody';out['early_l1_guard']=rejected('early l1 guard',lambda:chk(x))
    i=first(lambda r:act(r) and r['input']['t']<630. and r['decision']['l1']['applied'] and r['decision']['l1']['applied_turn']!=r['decision']['l1']['nn_turn'])
    x=R();k=x[i]['decision']['l1'];x[i]['decision']['l1']=dict(k,applied_turn=k['nn_turn']);x[i]['applied_action']['turn']=k['nn_turn'];x[i]['decision']['applied_turn']=k['nn_turn']
    x[i]['decision']['pd']=dict(x[i]['decision']['pd'],nn_turn=k['nn_turn'],applied_turn=k['nn_turn']);out['early_l1_turn_dropped']=rejected('early l1 turn dropped',lambda:chk(x))
    x=R();del x[i_act]['decision']['hg'];out['hg_missing']=rejected('hg missing',lambda:chk(x))
    # L1 が turn を変えた行に、PD を当てたまま（PD の turn を残す）
    i=first(lambda r:act(r) and r['input']['t']<630. and r['decision']['l1']['applied'] and r['decision']['pd']['flight_time'] is not None)
    x=R();q=x[i]['decision']['pd'];q.update(applied=True,reason='drag after own launch',applied_turn=(q['nn_turn']+1)%len(x[i]['turn_table']));x[i]['applied_action']['turn']=q['applied_turn'];x[i]['decision']['applied_turn']=q['applied_turn']
    out['pd_after_early_l1']=rejected('pd after early l1',lambda:chk(x))
    for key in ('rc','e1','pd'):
        x=R();del x[i_act]['decision'][key];out[key+'_missing']=rejected(key+' missing',lambda:chk(x))
    out['lc_rows_as_lch']=rejected('LC rows in lch',lambda:chk(copy.deepcopy(orig)))
    x=copy.deepcopy(orig);x[0]['decision']['g2']=dict(cp[i_act]['decision']['g2']);out['g2_in_lc']=rejected('g2 in LC',lambda:lc_verify.check_match(x,LC4,rn,pm))
    return out


def main():
    files=defaultdict(list)
    for m in sorted(glob.glob(str(LCC/'runs/confirmation_*_01/job01/recovered/files/*/matches/*_G_*_LC_normal'))):
        files[Path(m).name.split('_')[5]].append(Path(m))
    res=dict(matches=0,rows=0);by=defaultdict(list);tampers=None;tot=Counter()
    for opp in OPPS:
        assert len(files[opp])>=PER_OPP,(opp,len(files[opp]))
        for m in files[opp][:PER_OPP]:
            orig=rows_of(m/'s1_legal.jsonl.xz');rn,pm=nn_of(m,orig)
            base=lc_verify.check_match(orig,LC4,rn,pm)
            cp,st,trig=apply_hg(orig)
            got=lch_verify.check_match(cp,rn,pm);res['matches']+=1;res['rows']+=len(cp);tot.update(st)
            assert got['hg_triggered']==trig and got['g2_applied']==st['hold_rows'] and got['hg_l1_early_applied']==st['early_l1_applied'],(m.name,got['g2_applied'],st)
            for k in ('rc_records','pd_records','e1_records'):
                if k in base:assert got[k]==base[k],(k,m.name)
            by[opp].append(dict(trig=trig,hold=st['hold_rows'],pd_dropped=st['pd_dropped']))
            if tampers is None and opp in ('HS3','HK2') and trig and st['early_l1_applied']>0 and st['hold_rows']>0:
                try:tampers=tamper(cp,orig,rn,pm);res['tamper_match']=m.name
                except StopIteration:pass
    assert tampers is not None and all(v=='rejected' for v in tampers.values()),tampers
    res.update(tampers=tampers,totals=dict(tot),per_opponent={o:dict(n=len(by[o]),triggered=sum(x['trig'] for x in by[o]),pd_dropped=sum(x['pd_dropped'] for x in by[o])) for o in OPPS},
               status='passed',lch_verify_sha256=sha(HERE/'verify/lch_verify.py'),hg_verify_sha256=sha(HERE/'verify/hg_verify.py'),test_sha256=sha(Path(__file__)),posts=0,
               note='trajectories unchanged (the NN keeps the recorded path); not a performance estimate')
    assert sha(HERE/'verify/hg_verify.py')==sha(ROOT/'experiments/2026-12-08_hg-source/verify/hg_verify.py')
    save(HERE/'verify_checks.json',res)
    print(json.dumps({k:v for k,v in res.items() if k!='tampers'},ensure_ascii=False)[:1500]);print(tampers)


if __name__=='__main__':main()
