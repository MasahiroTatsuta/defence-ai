"""LCD adapter の手元検査。新しい対戦0。native互換性は探索の先頭jobの全行再計算（lcd_verify）で確かめる。
stub の世界は LCR の検査（experiments/2026-12-11_lcr-source/test_agent.py、その中の HG の検査の stub）をそのまま読み込み、1つの Agent に行を時間順に流す。
(1) 旗 LCD（LCR の旗＋RAID_STRIKER_CLIMB_DELAY_S=60）：各行の行動・判断が、LCR の adapter（LCR の候補ZIPと同一bytes、LCR の旗）の同じ行の行動・判断に、
    この検査の中で独立に書いた上昇の遅れを当てたものと一致する。遅れ：LCR が HR(a) を当てた行で、経過時刻が引き金の時刻（HG の検査の独立の引き金 indep_trigger）
    ＋60秒より前なら、pitch を hr_hold の nn_pitch に戻し、hr_hold を dict(applied=False, nn_pitch, applied_pitch=nn_pitch, altitude, command_deg=None,
    reason='climb delay') にする。引き金＋59・60・61秒の行を含む時間の並びで境目（ちょうど60秒は上がる）も確かめる。
(2) 旗 RAID_STRIKER_CLIMB_DELAY_S が無い：LCR の adapter と行動・判断が完全一致（LCR・LCH・LC の旗の組）。
(3) 変異（遅れ50・70秒、境目を「より後」に、引き金でなく高い航跡を初めて見た時刻から、遅れを全員の行に、遅れなし、遅れの後も上がらない）を必ず検出する。
出力 local_checks.json。"""
import ast,contextlib,copy,importlib.util,itertools,sys,types,zipfile
from collections import Counter
from pathlib import Path
HERE0=Path(__file__).resolve().parent
LCR_SOURCE=HERE0.parent/'2026-12-11_lcr-source'
for _m in ('common',):sys.modules.pop(_m,None)
sys.path.insert(0,str(LCR_SOURCE))
_spec=importlib.util.spec_from_file_location('lcr_test_agent',LCR_SOURCE/'test_agent.py');R=importlib.util.module_from_spec(_spec);sys.modules['lcr_test_agent']=R;_spec.loader.exec_module(R)
sys.path.remove(str(LCR_SOURCE));sys.modules.pop('common',None)
sys.path.insert(0,str(HERE0))
from common import HERE,ROOT,save,sha
assert HERE==HERE0
H=R.H;F=float
_pkg=types.ModuleType('lcd_test');_pkg.__path__=[str(HERE/'helpers')];sys.modules['lcd_test']=_pkg
import lcd_test.s1_adapter as adapter
base=R.adapter
assert Path(adapter.__file__).parent==HERE/'helpers' and Path(base.__file__).parent==LCR_SOURCE/'helpers'
assert zipfile.ZipFile(LCR_SOURCE/'LCR_candidate.zip').read('s1_adapter.py')==(LCR_SOURCE/'helpers/s1_adapter.py').read_bytes()
DELAY=60.0;DEADLINE=240.0
LCR_FLAGS=R.LCR_FLAGS
LCD_FLAGS=dict(LCR_FLAGS,RAID_STRIKER_CLIMB_DELAY_S=DELAY)
OFF_SETS=dict(LCR=dict(LCR_FLAGS,RAID_STRIKER_CLIMB_DELAY_S=None),LCH=dict(R.OFF_SETS['LCH'],RAID_STRIKER_CLIMB_DELAY_S=None),
              LC=dict(R.OFF_SETS['LC'],RAID_STRIKER_CLIMB_DELAY_S=None))
# 引き金＋59・60・61秒の行を含む並び（引き金は 180 秒と 240 秒）
LCD_TIMELINES={
  'hd180':[(F(0),('E_A',)),(F(150),('E_A','HF')),(F(180),('E_B','L_A','L_B')),(F(200),('E_A',)),(F(239),('E_C','HF')),(F(240),('E_B',)),(F(241),('E_A',)),
           (F(400),('E_B',)),(F(640),('E_A','L_A'))],
  'hd240':[(F(0),('E_B',)),(F(100),('E_A','HF')),(F(240),('E_A','L_A','L_B')),(F(260),('E_C',)),(F(299),('E_B',)),(F(300),('E_C',)),(F(301),('E_A',)),
           (F(650),('E_A',))]}
TL=dict(R.TL,**LCD_TIMELINES)
SET_A=set(R.HR_TIMELINES)|set(LCD_TIMELINES)


def set_flags(mod,flags):
    for k,v in flags.items():setattr(mod,k,v)


def expect(r0,d0,trig,t,c=None):
    """LCR の行（r0, d0）に上昇の遅れの独立の期待値を当てる。"""
    r=dict(r0);d=copy.deepcopy(d0);h=d0.get('hr_hold')
    if h is not None and h['applied']:
        tt=trig['trigger_time'];assert trig['active'] and tt is not None and tt<=DEADLINE
        if t<tt+DELAY:
            r['pitch']=h['nn_pitch']
            d['hr_hold']=dict(applied=False,nn_pitch=h['nn_pitch'],applied_pitch=h['nn_pitch'],altitude=h['altitude'],command_deg=None,reason='climb delay')
            if c is not None:c['delayed']+=1;c['delayed_changed']+=h['applied_pitch']!=h['nn_pitch'];c['boundary_59']+=t==tt+DELAY-1
        elif c is not None:
            c['hold_after_delay']+=1;c['boundary_60']+=t==tt+DELAY
    return r,d


def cases():
    for name in TL:
        for alt,layout,own,mws,(yaw,angle),action in itertools.product(R.ALTS if name in SET_A else (None,),H.LAYOUTS,('F1','F2','F3','F4'),
                                                                      ('none','ahead_left10'),R.E.GEOMS,H.ACTIONS):
            yield name,alt,layout,own,mws,yaw,angle,action


def sweep(mutation=None):
    c=Counter()
    for name,alt,layout,own,mws,yaw,angle,action in cases():
        tl=TL[name];trig=H.indep_trigger(tl)
        set_flags(base,LCR_FLAGS);want=R.run(base,own,tl,mws,yaw,angle,layout,action,alt)
        set_flags(adapter,LCD_FLAGS)
        with (mutation() if mutation else contextlib.nullcontext()):
            got=R.run(adapter,own,tl,mws,yaw,angle,layout,action,alt)
        for i,((gr,gd),(r0,d0),(t,keys)) in enumerate(zip(got,want,tl)):
            wr,wd=expect(r0,d0,trig[i],t,None if mutation else c)
            if mutation:
                if gr!=wr or gd!=wd:return 'detected'
                continue
            key=(name,alt,layout,own,mws,yaw,angle,action['turn'],i)
            assert gr==wr,(key,gr,wr)
            assert gd==wd,(key,{k:(gd.get(k),wd.get(k)) for k in set(gd)|set(wd) if gd.get(k)!=wd.get(k)})
            c['rows']+=1;c['gated_rows']+=bool(gd.get('hr',{}).get('gated'))
        c['sequences']+=1
    return 'not detected' if mutation else dict(c)


def flag_off_equal():
    n=0
    for label,flags in OFF_SETS.items():
        for name,layout,own,mws in itertools.product(TL,('A','D','E','F'),('F1','F2','F3','F4'),('none','ahead_left10')):
            yaw,angle=R.E.GEOMS[n%3];action=H.ACTIONS[n%2];alt=R.ALTS[n%4]
            set_flags(adapter,flags);set_flags(base,{k:v for k,v in flags.items() if k!='RAID_STRIKER_CLIMB_DELAY_S'})
            a=R.run(adapter,own,TL[name],mws,yaw,angle,layout,action,alt);b=R.run(base,own,TL[name],mws,yaw,angle,layout,action,alt)
            assert a==b and all(d.get('hr_hold',{}).get('reason')!='climb delay' for _,d in a),(label,name,layout,own,mws);n+=1
    set_flags(base,LCR_FLAGS)
    return n


patched=R.patched


def _strict_boundary():
    orig=adapter.hr.climb_ready
    def f(g,t,delay):return orig(g,t,delay) and t>float(g['trigger_time'])+delay
    return patched(adapter.hr,climb_ready=f)


def _delay_everyone():
    orig=adapter._raid_striker_hold
    def f(agent,snapshot,decision,action):
        out,rec=orig(agent,snapshot,decision,action)
        if adapter._gated(decision) and snapshot is not None and rec['reason'] in ('not a striker','S1 not intervening') and \
           not adapter.hr.climb_ready(decision['hr'],snapshot[0],adapter.RAID_STRIKER_CLIMB_DELAY_S):
            rec=dict(rec,reason='climb delay')
        return out,rec
    return patched(adapter,_raid_striker_hold=f)


def _never_climb():
    return patched(adapter.hr,climb_ready=lambda g,t,delay:False)


MUTATIONS={'delay_50':lambda:patched(adapter,RAID_STRIKER_CLIMB_DELAY_S=50.0),'delay_70':lambda:patched(adapter,RAID_STRIKER_CLIMB_DELAY_S=70.0),
  'strict_boundary':_strict_boundary,'no_delay':lambda:patched(adapter,RAID_STRIKER_CLIMB_DELAY_S=None),'delay_everyone':_delay_everyone,'never_climb':_never_climb,
  'from_high_time':None}


def _high_time_mutation():
    """HG の high_time（高い速い航跡を初めて見た時刻）から測る：引き金の行の記録の high_time を使う。"""
    orig=adapter._raid_striker_hold
    def f(agent,snapshot,decision,action):
        g=decision.get('hr');hg=decision.get('hg')
        if g and g.get('gated') and hg and hg.get('high_time') is not None:
            d2=dict(decision);d2['hr']=dict(g,trigger_time=hg['high_time']);return orig(agent,snapshot,d2,action)
        return orig(agent,snapshot,decision,action)
    return patched(adapter,_raid_striker_hold=f)


MUTATIONS['from_high_time']=_high_time_mutation


def main():
    got=sweep()
    assert got['delayed']>0 and got['delayed_changed']>0 and got['hold_after_delay']>0 and got['boundary_59']>0 and got['boundary_60']>0,got
    off=flag_off_equal()
    mut={}
    for k,m in MUTATIONS.items():
        mut[k]=sweep(m);assert mut[k]=='detected',(k,mut[k])
    ref=zipfile.ZipFile(LCR_SOURCE/'LCR_candidate.zip')
    other=all(p.read_bytes()==ref.read(p.name) for p in (HERE/'helpers').glob('*.py') if p.name not in ('s1_adapter.py','s1_arm.py','hr_reference.py'))
    assert other
    save(HERE/'local_checks.json',dict(status='passed',sweep=got,flag_off_sequences=off,mutations=mut,other_helpers_equal_LCR=other,
         adapter_sha256=sha(HERE/'helpers/s1_adapter.py'),hr_reference_sha256=sha(HERE/'helpers/hr_reference.py'),test_sha256=sha(Path(__file__)),
         lcr_adapter_sha256=sha(LCR_SOURCE/'helpers/s1_adapter.py'),
         not_checked='native behaviour on Kaggle; checked by the first job of the exploration (full row recomputation by lcd_verify)',posts=0))
    print('passed',got,'off',off,mut)


if __name__=='__main__':main()
