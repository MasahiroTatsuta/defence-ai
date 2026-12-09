"""HGのHost検査器（verify/hg_verify.py）の手元検査。新しい対戦0。
RC探索の実記録（L2の腕のGブロックの試合、5相手）へ、この検査の中でHGを当てはめた写しを作り、hg_verify が受け入れること、改ざんを拒否することを確かめる。
- 引き金：この検査の中で独立に書いた規則（機体ごと、記録の順）で計算し、hg_reference.step と全行で一致することも確かめる。
- 働いている行：630秒より前は l1_reference.decide を評価し、当たれば turn を守りの位置の方位へ（記録した基底で機体基準へ移し、turn 表の最も近い番号）。
  守り役で自機MWSが無い行は g2_reference.decide_hold で pitch を変える。軌跡は実記録のまま（NN の行動がそのまま続くと仮定した写し）。
- 改ざん：引き金の時刻・働きの印の反転・早すぎる引き金・g2 の pitch・働いていない行の g2・g2 無しの pitch の変更・早い行の l1 の守り役・
  早い行の l1 の取り消し（turn だけ残す）・働いていない早い行の l1・hg の記録の欠け・invalid・記録の航跡の書き換え・機体の行の時刻の逆行・
  ほかの因子の記録（rc）・L2 の腕に hg の記録・守り役以外の高度保持・hg の項目の追加、をそれぞれ拒否する。
- L2 の原本は 'L2' として受け入れ、引き金を当てた診断（would_trigger）を返す。
- 当てはめで数えた値は、設計の仕組みの確認の見込みにする（(a) 速攻型の引き金の割合、(b) 引き金が働いた試合の高度保持の行、(c) 引き金＋180秒以降の高度）。
出力 verify_checks.json。"""
import copy,glob,json,lzma,math,statistics,sys
from collections import Counter,defaultdict
from pathlib import Path
from common import HERE,ROOT,save,sha
sys.path.insert(0,str(HERE/'verify'))
import hg_reference as hg
import hg_verify
import l1_reference as l1
import g2_reference as g2
from s1_reference import is_escort_track
RCE=ROOT/'experiments/2026-12-06_rc-exploration'
OPPS=('HS3','HK2','BMR','B26','A25')
PER_OPP=12


def rows_of(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def indep_counts(enemies):
    hi=lo=0
    for p,v in enemies:
        if not all(math.isfinite(float(x)) for x in (*p,*v)):continue
        if 105000.<=p[0]<=155000. and abs(-p[2]-10000.)<=500. and 180.<=math.hypot(v[0],v[1])<=330.:continue
        if -p[2]>=10500. and math.sqrt(sum(float(x)**2 for x in v))>=400.:hi+=1
        elif -p[2]<6000.:lo+=1
    return hi,lo


def indep_trigger(rows):
    st={};out=[]
    for r in rows:
        own=r['input']['own'];s=st.setdefault(own,dict(h=None,l=None,trig=None));t=float(r['input']['t'])
        hi,lo=indep_counts(r['input']['enemies'])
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
    """実記録（L2）の行へHGを当てはめた写しと、数えた値。"""
    trig=indep_trigger(rows);ref=hg_verify.replay(rows)
    assert ref==trig,'hg_reference differs from the independent trigger'
    out=[];stats=Counter();alts=[]
    for r,h in zip(rows,trig):
        r=copy.deepcopy(r);a=r['applied_action'];d=r['decision'];inp=r['input'];t=float(inp['t']);own=inp['own']
        d['hg']=dict(h,reason='evaluated')
        if h['active']:
            stats['active_rows']+=1
            rec=d['l1']
            if t<630.:
                assert rec['reason']=='before the switch time' and a['turn']==rec['nn_turn']
                p1=d.get('p1');assigned=None if p1 is None or str(p1.get('reason')).startswith('invalid') else bool(p1['applied'])
                got=l1.decide(own,[(f['name'],tuple(f['p']),f['ammo']) for f in inp['friends']],tuple(inp['escort']['p']),d.get('strikers'),assigned,inp.get('own_mws'))
                rec=dict(got,nn_turn=rec['nn_turn'],applied_turn=rec['nn_turn'])
                if got['applied']:
                    b=got['bearing'];wanted=[math.cos(b)*x+math.sin(b)*y for x,y in zip(*r['team_basis'])]
                    body=math.atan2(sum(x*y for x,y in zip(wanted,r['body_basis'][1])),sum(x*y for x,y in zip(wanted,r['body_basis'][0])))
                    sel=nearest(r['turn_table'],body,rec['nn_turn']);rec.update(body_relative_bearing=body,applied_turn=sel)
                    a['turn']=sel;d['applied_turn']=sel;stats['early_l1_applied']+=1;stats['early_turn_changed']+=sel!=rec['nn_turn']
                d['l1']=rec
            guard=None if str(rec.get('reason')).startswith('invalid') else rec.get('guard')
            me=[f for f in inp['friends'] if f['name']==own];alt=-float(me[0]['p'][2])
            nn_pitch=r['nn_action']['pitch'];assert a['pitch']==nn_pitch
            got=g2.decide_hold(own,nn_pitch,guard,inp.get('own_mws'),alt,r['pitch_table'])
            d['g2']=dict(got,nn_pitch=nn_pitch,guard=guard,altitude=alt)
            a['pitch']=got['applied_pitch']
            if got['applied']:
                stats['hold_rows']+=1
                if t>=h['trigger_time']+180.:alts.append(alt)
        out.append(r)
    return out,stats,alts,any(h['active'] for h in trig)


def expect_violation(rows,arm,what):
    try:hg_verify.check_match(rows,arm)
    except hg_verify.Violation:return 'rejected'
    raise AssertionError('tampering accepted: '+what)


def first(rows,pred):
    return next(i for i,r in enumerate(rows) if pred(r))


def tamper_cases(copy_rows,orig_rows):
    R=lambda:copy.deepcopy(copy_rows)
    out={}
    act=lambda r:r['decision']['hg']['active']
    i_act=first(copy_rows,act);i_in=first(copy_rows,lambda r:not act(r))
    x=R();x[i_act]['decision']['hg']['trigger_time']+=1.;out['trigger_time']=expect_violation(x,'HGL','trigger time')
    x=R();x[i_act]['decision']['hg']['active']=False;out['active_flip']=expect_violation(x,'HGL','active flip')
    x=R()
    for r in x:r['decision']['hg']=dict(r['decision']['hg'],active=True,trigger_time=0.)
    out['early_trigger']=expect_violation(x,'HGL','trigger from the start')
    i=first(copy_rows,lambda r:act(r) and r['decision']['g2']['applied'])
    x=R();g=x[i]['decision']['g2'];g['applied_pitch']=(g['applied_pitch']+1)%len(x[i]['pitch_table']);x[i]['applied_action']['pitch']=g['applied_pitch']
    out['g2_pitch']=expect_violation(x,'HGL','g2 pitch')
    x=R();x[i_in]['decision']['g2']=dict(applied=False,nn_pitch=x[i_in]['nn_action']['pitch'],applied_pitch=x[i_in]['nn_action']['pitch'],guard=None,altitude=None,command_deg=None,reason='no guard')
    out['g2_on_inactive']=expect_violation(x,'HGL','g2 on an inactive row')
    x=R();x[i_in]['applied_action']['pitch']=(x[i_in]['nn_action']['pitch']+1)%len(x[i_in]['pitch_table']);out['pitch_without_hg']=expect_violation(x,'HGL','pitch change without hg')
    i=first(copy_rows,lambda r:act(r) and r['input']['t']<630. and r['decision']['l1']['guard'] is not None)
    x=R();x[i]['decision']['l1']['guard']='nobody';out['early_l1_guard']=expect_violation(x,'HGL','early l1 guard')
    i=first(copy_rows,lambda r:act(r) and r['input']['t']<630. and r['decision']['l1']['applied'] and r['decision']['l1']['applied_turn']!=r['decision']['l1']['nn_turn'])
    x=R();x[i]['decision']['l1']=dict(x[i]['decision']['l1'],applied=False,reason='within the leash');out['early_l1_unapplied']=expect_violation(x,'HGL','early l1 unapplied with turn kept')
    x=R();k=x[i]['decision']['l1'];x[i]['decision']['l1']=dict(k,applied_turn=k['nn_turn']);x[i]['applied_action']['turn']=k['nn_turn'];x[i]['decision']['applied_turn']=k['nn_turn']
    out['early_l1_turn_dropped']=expect_violation(x,'HGL','early l1 applied without the turn')
    j=first(copy_rows,lambda r:not act(r) and r['input']['t']<630.)
    x=R();src=copy_rows[i]['decision']['l1'];x[j]['decision']['l1']=dict(src);out['l1_on_inactive_early']=expect_violation(x,'HGL','l1 evaluated on an inactive early row')
    x=R();del x[i_act]['decision']['hg'];out['hg_missing']=expect_violation(x,'HGL','missing hg')
    x=R();x[i_act]['decision']['hg']['reason']='invalid: x';out['hg_invalid']=expect_violation(x,'HGL','invalid hg')
    x=R();x[i_act]['decision']['hg']['extra']=1;out['hg_extra_key']=expect_violation(x,'HGL','extra hg key')
    i=first(copy_rows,lambda r:r['decision']['hg']['high']>=1)
    x=R();x[i]['input']['enemies']=[[p,[0.,0.,0.]] for p,v in x[i]['input']['enemies']];out['enemies_rewritten']=expect_violation(x,'HGL','enemies rewritten')
    own=copy_rows[0]['input']['own'];idx=[k for k,r in enumerate(copy_rows) if r['input']['own']==own]
    x=R();x[idx[0]],x[idx[5]]=x[idx[5]],x[idx[0]];out['time_backwards']=expect_violation(x,'HGL','time backwards')
    x=R();x[i_act]['decision']['rc']=dict(applied=False);out['other_factor']=expect_violation(x,'HGL','rc record')
    x=copy.deepcopy(orig_rows);x[0]['decision']['hg']=dict(copy_rows[0]['decision']['hg']);out['l2_with_hg']=expect_violation(x,'L2','hg in L2')
    i=first(copy_rows,lambda r:act(r) and not r['decision']['g2']['applied'] and r['decision']['g2']['reason']=='not the guard' and r['input'].get('own_mws') is False)
    x=R();g=x[i]['decision']['g2'];me=[f for f in x[i]['input']['friends'] if f['name']==x[i]['input']['own']][0]
    want=g2.decide_hold(x[i]['input']['own'],g['nn_pitch'],x[i]['input']['own'],False,-me['p'][2],x[i]['pitch_table'])
    g.update(want);x[i]['applied_action']['pitch']=want['applied_pitch'];out['hold_not_guard']=expect_violation(x,'HGL','hold outside the guard')
    return out


def main():
    files=defaultdict(list)
    for m in sorted(glob.glob(str(RCE/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_L2_normal'))):
        files[Path(m).name.split('_')[5]].append(Path(m))
    res=dict(matches={},accepted_hgl=0,accepted_l2=0,rows=0)
    by=defaultdict(list);tampers=None
    for opp in OPPS:
        for m in files[opp][:PER_OPP]:
            orig=rows_of(m/'s1_legal.jsonl.xz')
            l2=hg_verify.check_match(orig,'L2');res['accepted_l2']+=1
            cp,stats,alts,trig=apply_hg(orig)
            got=hg_verify.check_match(cp,'HGL');res['accepted_hgl']+=1;res['rows']+=len(cp)
            assert got['hg_triggered']==trig==l2['would_trigger'] and got['g2_applied']==stats['hold_rows'] and got['hold_altitudes_after_trigger_180']==alts,(m.name,got['g2_applied'],stats)
            assert got['hg_l1_early_applied']==stats['early_l1_applied'],(m.name,)
            by[opp].append(dict(trig=trig,hold=stats['hold_rows'],alts=alts,early_applied=stats['early_l1_applied'],early_changed=stats['early_turn_changed']))
            if tampers is None and opp in ('HS3','HK2') and trig and stats['early_turn_changed']>0 and stats['hold_rows']>0:
                tampers=tamper_cases(cp,orig);res['tamper_match']=m.name
    assert tampers is not None and all(v=='rejected' for v in tampers.values()),tampers
    res['tampers']=tampers
    hunters=[x for o in ('HS3','HK2') for x in by[o]];trig_all=[x for o in OPPS for x in by[o] if x['trig']]
    alts=[a for x in trig_all for a in x['alts']]
    res['projection']=dict(per_opponent={o:dict(n=len(by[o]),triggered=sum(x['trig'] for x in by[o])) for o in OPPS},
        a_hunter_trigger_rate=sum(x['trig'] for x in hunters)/len(hunters),b_hold_rows_per_triggered=statistics.mean(x['hold'] for x in trig_all),
        c_altitude_median_after_trigger_180=statistics.median(alts) if alts else None,note='trajectories unchanged (the NN keeps the recorded path); not a performance estimate')
    res.update(status='passed',hg_verify_sha256=sha(HERE/'verify/hg_verify.py'),hg_reference_sha256=sha(HERE/'verify/hg_reference.py'),test_sha256=sha(Path(__file__)),posts=0)
    assert (HERE/'verify/hg_reference.py').read_bytes()==(HERE/'helpers/hg_reference.py').read_bytes()
    save(HERE/'verify_checks.json',res)
    print(json.dumps({k:v for k,v in res.items() if k!='tampers'},ensure_ascii=False)[:1500]);print(tampers)


if __name__=='__main__':main()
