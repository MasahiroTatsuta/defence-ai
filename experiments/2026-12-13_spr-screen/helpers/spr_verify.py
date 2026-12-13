"""SPR の deploy の行の検査（Kaggle の s1_check と Host の verify.py が同じコードで呼ぶ）。設計：experiments/2026-12-13_spr-design/design.md。
SPR の腕の各行について、記録 decision['spr'] を合法の入力（記録の input）から全行で再計算して確かめ、SPR を元へ戻した行の写しを返す。
戻した行は LCD の行と同じ形になり、s1_check はそれを LCD と同じ検査（S1・P1・L1・PD の turn の変換、lcd_verify の全行再計算〈RC → PD → HR → E2 → HG → L2〉、
EVF の control の行）に通す。deploy が実際に使った方位・pitch（last_action_obs）は、戻す前の行動（SPR の後）で s1_check が確かめる。
再計算すること：
- 2つ目の S1（StrikerSwitch(spr_reference.STRIKERS)、機体ごとに全行で進める）の strikers・mode・intervenes。
- 働く行（spr_reference.active_phase：HR の gate〈記録の hr、lcd_verify が全行再計算する〉なら race、gate でなく200秒未満なら early）。
- 変えない理由の順（inactive → not a sprint striker → S1 not intervening → 2機目の guard → 2機目の another turn rule〈p1・l1・pd の順〉）。
- 働く行：目標点までの水平距離・避ける航跡の数・避ける角度と最接近の距離の表（spr_reference）、記録した基底での機体基準の方位（S1 と同じ式、2e-11）、
  turn の番号（S1 と同じ nearest）、pitch（s3_reference.decide_hold。race で上昇の遅れの間〈hr_reference.climb_ready が False〉は高度10,000m未満なら変えない）。
- 最後の行動の turn・pitch が記録の applied_turn・applied_pitch と同じで、変えた行では decision['applied_turn'] もそれ。"""
import copy,math
# 12/14 Host 側だけ：目標点は完全一致→相対1e-9（Kaggle〈Linux〉と Host〈macOS〉の三角関数の丸めで最下位1桁〈約1.5e-11 m〉ずれた2試合、incidents.md）。
# Kaggle へ送る spr_helpers.zip の写しは完全一致のまま（凍結の bytes を変えない）。
from collections import Counter
import spr_reference as spr
import s3_reference as s3
import hr_reference as hr
from s1_reference import Aircraft,StrikerSwitch,is_escort_track
CLIMB_DELAY_S=60.0   # LCD の RAID_STRIKER_CLIMB_DELAY_S（s1_probe が腕の旗を確かめる）
KEYS=('applied','phase','strikers','mode','intervenes','role','target','bearing','target_distance','offset_deg','threats','min_cpa','cpa_by_offset',
      'avoid_reason','body_relative_bearing','in_turn','applied_turn','in_pitch','applied_pitch','altitude','delay','command_deg','reason')


def angle(x):return math.atan2(math.sin(x),math.cos(x))


def nearest(table,relative,original):
    errors=[abs(float(v)-relative) for v in table];best=min(errors)
    ties=[i for i,e in enumerate(errors) if abs(e-best)<=1e-12]
    return original if original in ties else min(ties)


def aircraft(v):return Aircraft(v['name'],tuple(v['p']),tuple(v['v']),v['ammo'])


class SprCheck:
    def __init__(self):
        self.switches={};self.c=Counter();self.altitudes=[]

    def row(self,row):
        """1行を確かめ、SPR を元へ戻した行の写しを返す（元の行は変えない）。"""
        s=row['input'];d=row['decision'];rec=d.get('spr');applied=row['applied_action'];own_name=s['own']
        assert isinstance(rec,dict) and set(rec)==set(KEYS),('spr record',s['t'],rec)
        assert not str(rec['reason']).startswith('invalid'),('spr invalid',s['t'],rec['reason'])
        sw=self.switches.setdefault(row['agent'],StrikerSwitch(spr.STRIKERS))
        second=sw.step(s['t'],own_name,[aircraft(f) for f in s['friends']],aircraft(s['escort']),[(tuple(p),tuple(v)) for p,v in s['enemies']],s['own_mws'])
        assert rec['strikers']==(None if second['strikers'] is None else list(second['strikers'])) and rec['mode']==second['mode'] and rec['intervenes']==second['intervenes'],(s['t'],rec,second)
        gated=(d.get('hr') or {}).get('gated') is True
        phase=spr.active_phase(s['t'],gated);assert rec['phase']==phase,(s['t'],rec['phase'],phase)
        in_turn,in_pitch=int(rec['in_turn']),int(rec['in_pitch'])
        role=None
        if phase is None:reason='inactive'
        elif second['strikers'] is None or own_name not in second['strikers']:reason='not a sprint striker'
        else:
            role='primary' if d.get('strikers') is not None and own_name in d['strikers'] else 'second'
            if second['intervenes'] is not True or second['mode'] not in s3.INTERVENING_MODES:reason='S1 not intervening'
            elif role=='second' and (d.get('l1') or {}).get('guard')==own_name:reason='guard'
            else:
                other=[k for k in ('p1','l1','pd') if role=='second' and (d.get(k) or {}).get('applied')]
                reason='another turn rule: '+other[0] if other else 'sprint'
        assert rec['role']==role and rec['reason']==reason,(s['t'],rec['role'],role,rec['reason'],reason)
        self.c['rows']+=1;self.c['phase_'+str(phase)]+=1
        if reason!='sprint':
            assert rec['applied'] is False and rec['applied_turn']==in_turn and rec['applied_pitch']==in_pitch,(s['t'],rec)
            self.c['kept']+=1
        else:
            assert not s['own_mws']
            mine=[f for f in s['friends'] if f['name']==own_name];assert len(mine)==1
            own_p=tuple(float(x) for x in mine[0]['p']);own_v=tuple(float(x) for x in mine[0]['v'])
            target=tuple(float(x) for x in second['target']);dist=math.hypot(target[0]-own_p[0],target[1]-own_p[1])
            assert len(rec['target'])==len(target)==2 and all(math.isfinite(a) and abs(a-b)<=1e-9*max(1.,abs(b)) for a,b in zip(rec['target'],target)) and abs(rec['target_distance']-dist)<=1e-6*max(1.,dist) and abs(angle(rec['bearing']-second['bearing']))<2e-12
            threats=spr.threat_tracks(own_p,[(tuple(p),tuple(v)) for p,v in s['enemies']],is_escort_track)
            avoid=spr.choose_offset(own_p,own_v,float(second['bearing']),dist,threats)
            assert rec['threats']==len(threats) and rec['offset_deg']==avoid['offset_deg'] and rec['avoid_reason']==avoid['reason'],(s['t'],rec,avoid)
            if avoid['cpa_by_offset'] is None:assert rec['cpa_by_offset'] is None and rec['min_cpa'] is None
            else:
                assert [o for o,_ in rec['cpa_by_offset']]==[o for o,_ in avoid['cpa_by_offset']]
                assert all(abs(a-b)<=1e-6 for (_,a),(_,b) in zip(rec['cpa_by_offset'],avoid['cpa_by_offset'])) and abs(rec['min_cpa']-avoid['min_cpa'])<=1e-6
            b=float(second['bearing'])+math.radians(avoid['offset_deg'])
            wanted=[math.cos(b)*x+math.sin(b)*y for x,y in zip(*row['team_basis'])]
            body=math.atan2(sum(x*y for x,y in zip(wanted,row['body_basis'][1])),sum(x*y for x,y in zip(wanted,row['body_basis'][0])))
            error=abs(angle(body-rec['body_relative_bearing']));assert error<2e-11,('sprint body horizontal conversion',body,rec['body_relative_bearing'],error)
            turn=nearest(row['turn_table'],rec['body_relative_bearing'],in_turn)
            altitude=-own_p[2]
            delay=phase=='race' and not hr.climb_ready(d['hr'],s['t'],CLIMB_DELAY_S)
            hold=s3.decide_hold(own_name,in_pitch,list(second['strikers']),second['mode'],second['intervenes'],altitude,[float(x) for x in row['pitch_table']])
            pitch=int(hold['applied_pitch']) if hold['applied'] and not (delay and altitude<spr.HIGH_M) else in_pitch
            assert rec['applied_turn']==turn and rec['applied_pitch']==pitch and rec['delay']==delay and rec['altitude']==altitude and rec['command_deg']==hold['command_deg'],(s['t'],rec,turn,pitch,delay)
            assert rec['applied']==(turn!=in_turn or pitch!=in_pitch)
            self.c['sprint']+=1;self.c['role_'+role]+=1;self.c['avoid_'+avoid['reason'].replace(' ','_')]+=1;self.c['offset_nonzero']+=avoid['offset_deg']!=0.
            self.c['applied']+=rec['applied'];self.c['turn_changed']+=turn!=in_turn;self.c['pitch_changed']+=pitch!=in_pitch
            self.c['delay_low_kept']+=bool(delay and altitude<spr.HIGH_M);self.c['race_sprint']+=phase=='race'
            if s['t']>=120.:self.altitudes.append(altitude)
        assert int(applied['turn'])==rec['applied_turn'] and int(applied['pitch'])==rec['applied_pitch'],('final action differs from the SPR record',s['t'])
        assert d['applied_turn']==int(applied['turn'])
        out=copy.deepcopy(row);out['decision'].pop('spr')
        out['applied_action']=dict(out['applied_action'],turn=in_turn,pitch=in_pitch);out['decision']['applied_turn']=in_turn
        return out

    def counts(self):
        """rules に入れる SPR の集計（整数と記録の高度の中央値だけ：Host と Kaggle で一致する）。"""
        out={'spr_'+k:int(v) for k,v in sorted(self.c.items())}
        xs=sorted(self.altitudes)
        out['spr_altitude_median_after120_m']=None if not xs else (xs[len(xs)//2] if len(xs)%2 else (xs[len(xs)//2-1]+xs[len(xs)//2])/2.)
        out['spr_altitude_rows_after120']=len(xs)
        return out
