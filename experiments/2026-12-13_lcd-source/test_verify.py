"""LCD の Host 検査器（verify/lcd_verify.py）の手元検査。新しい対戦0。
LCR 探索（experiments/2026-12-11_lcr-exploration）の実記録（LCR の腕の G ブロック、5相手×12試合。Kaggle 上の LCR の行で、Host 検査に合格済み）へ、
この検査の中で独立に書いた上昇の遅れを当てはめた写しを作り、lcd_verify が受け入れること、改ざんを拒否することを確かめる。
- 遅れの当てはめ：hr_hold が当たった行（applied）のうち、経過時刻が gate の引き金の時刻＋60秒より前の行は、pitch を hr_hold の nn_pitch に戻し、
  hr_hold を dict(applied=False, nn_pitch, applied_pitch=nn_pitch, altitude, command_deg=None, reason='climb delay') にする。
  軌跡は実記録のまま（行動がそのまま続くと仮定した写し）。性能の見積もりではない。
- 原本（LCR の行）は lcr_verify で受け入れ、lcd_verify では拒否（引き金＋60秒より前に上がっている）。LCD の写しは lcr_verify で拒否（'climb delay' を知らない）。
- 改ざん：遅れの行で上がる・遅れの後の行を 'climb delay' にする・遅れの行の pitch を変える・遅れの行の高度・遅れの行の command_deg・
  突破役でない行を 'climb delay' にする・引き金＋59秒の行で上がる、をそれぞれ拒否する。
出力 verify_checks.json。"""
import copy,glob,json,lzma,math,sys
from collections import Counter,defaultdict
from pathlib import Path
from common import HERE,ROOT,save,sha
sys.path.insert(0,str(HERE/'verify'))
import lcd_verify,lcr_verify,rc_verify,pd_verify
LCRX=ROOT/'experiments/2026-12-11_lcr-exploration'
OPPS=('HS3','HK2','BMR','B26','A25')
PER_OPP=12
DELAY=60.0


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


def apply_delay(rows):
    out=[];st=Counter()
    for r in rows:
        r=copy.deepcopy(r);h=r['decision']['hr_hold'];g=r['decision']['hr'];t=float(r['input']['t'])
        if h['applied']:
            assert g['gated'] is True and r['input']['own_mws'] is False
            if t<float(g['trigger_time'])+DELAY:
                pre=h['nn_pitch']
                r['decision']['hr_hold']=dict(applied=False,nn_pitch=pre,applied_pitch=pre,altitude=h['altitude'],command_deg=None,reason='climb delay')
                r['applied_action']['pitch']=pre;st['delayed']+=1;st['delayed_changed']+=h['applied_pitch']!=pre
                st['delayed_59']+=t==float(g['trigger_time'])+DELAY-1
            else:
                st['hold']+=1;st['hold_changed']+=h['applied_pitch']!=h['nn_pitch']
                if t>=float(g['trigger_time'])+DELAY+180.:st['hold_after_240']+=1
                st['hold_at_60']+=t==float(g['trigger_time'])+DELAY
        out.append(r)
    return out,st


def rejected(what,fn):
    try:fn()
    except lcd_verify.Violation:return 'rejected'
    raise AssertionError('tampering accepted: '+what)


def tamper(cp,orig,rn,pm):
    R=lambda:copy.deepcopy(cp);chk=lambda x:lcd_verify.check_match(x,rn,pm);out={}
    first=lambda pred:next(i for i,r in enumerate(cp) if pred(r))
    i_d=first(lambda r:r['decision']['hr_hold']['reason']=='climb delay' and r['decision']['hr_hold']['nn_pitch']!=orig_pitch(orig,r))
    j=[k for k,r in enumerate(orig) if r['input']['t']==cp[i_d]['input']['t'] and r['input']['own']==cp[i_d]['input']['own']][0]
    x=R();x[i_d]['decision']['hr_hold']=copy.deepcopy(orig[j]['decision']['hr_hold']);x[i_d]['applied_action']['pitch']=orig[j]['applied_action']['pitch']
    out['climb_inside_delay']=rejected('climb inside the delay',lambda:chk(x))
    i_h=first(lambda r:r['decision']['hr_hold']['applied'])
    x=R();h=x[i_h]['decision']['hr_hold'];pre=h['nn_pitch']
    x[i_h]['decision']['hr_hold']=dict(applied=False,nn_pitch=pre,applied_pitch=pre,altitude=h['altitude'],command_deg=None,reason='climb delay')
    x[i_h]['applied_action']['pitch']=pre;out['delay_after_60s']=rejected('delay after 60 s',lambda:chk(x))
    x=R();h=x[i_d]['decision']['hr_hold'];h['applied_pitch']=(h['applied_pitch']+1)%len(x[i_d]['pitch_table']);x[i_d]['applied_action']['pitch']=h['applied_pitch']
    out['delay_pitch_changed']=rejected('pitch changed in the delay',lambda:chk(x))
    x=R();x[i_d]['decision']['hr_hold']['altitude']+=1.;out['delay_altitude']=rejected('delay altitude',lambda:chk(x))
    x=R();x[i_d]['decision']['hr_hold']['command_deg']=10.;out['delay_command']=rejected('delay command',lambda:chk(x))
    i_n=first(lambda r:r['decision']['hr']['gated'] and r['decision']['hr_hold']['reason']=='not a striker')
    x=R();x[i_n]['decision']['hr_hold']['reason']='climb delay';out['delay_on_a_support']=rejected('delay on a support',lambda:chk(x))
    k59=[i for i,r in enumerate(cp) if r['decision']['hr_hold']['reason']=='climb delay' and float(r['input']['t'])==float(r['decision']['hr']['trigger_time'])+DELAY-1]
    if k59:
        i=k59[0];jj=[k for k,r in enumerate(orig) if r['input']['t']==cp[i]['input']['t'] and r['input']['own']==cp[i]['input']['own']][0]
        x=R();x[i]['decision']['hr_hold']=copy.deepcopy(orig[jj]['decision']['hr_hold']);x[i]['applied_action']['pitch']=orig[jj]['applied_action']['pitch']
        out['climb_at_59s']=rejected('climb at trigger + 59 s',lambda:chk(x))
    out['lcr_rows_as_lcd']=rejected('LCR rows in lcd',lambda:chk(copy.deepcopy(orig)))
    try:
        lcr_verify.check_match(copy.deepcopy(cp),rn,pm);raise AssertionError('LCD rows accepted by lcr_verify')
    except lcr_verify.Violation:out['lcd_rows_as_lcr']='rejected'
    return out


def orig_pitch(orig,r):
    for o in orig:
        if o['input']['t']==r['input']['t'] and o['input']['own']==r['input']['own']:return o['applied_action']['pitch']
    raise KeyError('row')


def main():
    files=defaultdict(list)
    for m in sorted(glob.glob(str(LCRX/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_LCR_normal'))):
        files[Path(m).name.split('_')[5]].append(Path(m))
    res=dict(matches=0,rows=0);by=defaultdict(list);tampers=None;tot=Counter();alts=[]
    for opp in OPPS:
        assert len(files[opp])>=PER_OPP,(opp,len(files[opp]))
        for m in files[opp][:PER_OPP]:
            orig=rows_of(m/'s1_legal.jsonl.xz');rn,pm=nn_of(m,orig)
            base=lcr_verify.check_match(orig,rn,pm)
            cp,st=apply_delay(orig)
            got=lcd_verify.check_match(cp,rn,pm);res['matches']+=1;res['rows']+=len(cp);tot.update(st)
            assert (got['hr_hold_delayed'],got['hr_hold_applied'],got['hr_hold_changed'])==(st['delayed'],st['hold'],st['hold_changed']),(m.name,got,st)
            assert len(got['hr_hold_altitudes_after_trigger_240'])==st['hold_after_240']
            alts+=got['hr_hold_altitudes_after_trigger_240']
            for k in ('rc_records','pd_records','e1_records','e2_records','hg_records','g2_applied','hg_triggered','hr_gated_rows','hr_high_limit_rows','hr_target_restored'):
                if k in base:assert got[k]==base[k],(k,m.name)
            by[opp].append(dict(gated=got['hr_gated_rows']>0,delayed=st['delayed'],hold=st['hold']))
            if tampers is None and opp in ('HS3','HK2') and st['delayed_changed']>0 and st['hold']>0:
                tampers=tamper(cp,orig,rn,pm);res['tamper_match']=m.name
    assert tampers is not None and all(v=='rejected' for v in tampers.values()),tampers
    res.update(tampers=tampers,totals=dict(tot),per_opponent={o:dict(n=len(by[o]),gated=sum(x['gated'] for x in by[o]),delayed_rows=sum(x['delayed'] for x in by[o]),
               hold_rows=sum(x['hold'] for x in by[o])) for o in OPPS},
               copy_hold_altitude_median_after_trigger_240=sorted(alts)[len(alts)//2] if alts else None,
               status='passed',lcd_verify_sha256=sha(HERE/'verify/lcd_verify.py'),lcr_verify_sha256=sha(HERE/'verify/lcr_verify.py'),test_sha256=sha(Path(__file__)),posts=0,
               note='trajectories unchanged (the recorded LCR path; the delayed striker still climbs in the copies); not a performance estimate')
    assert sha(HERE/'verify/lcr_verify.py')==sha(ROOT/'experiments/2026-12-11_lcr-source/verify/lcr_verify.py')
    save(HERE/'verify_checks.json',res)
    print(json.dumps({k:v for k,v in res.items() if k!='tampers'},ensure_ascii=False)[:1800]);print(tampers)


if __name__=='__main__':main()
