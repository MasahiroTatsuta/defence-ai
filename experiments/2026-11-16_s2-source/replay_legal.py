"""既存のS1a追試180戦の合法入力（自軍側）へS2の参照を開ループで当てる。元の軌跡はS2に従っていないので、性能の証拠にはしない。
確認するのは：実記録で参照が例外・非有限・表の不一致を出さないこと、介入時刻の高度の分布、(a)と(d)だけで数えた差し替え候補の上限。
(b)発射可否と(c)RNormはnativeの関数が要るのでここでは評価しない。"""
import glob,json,lzma,math,sys,types,collections
from common import HERE,ROOT,save
pkg=types.ModuleType('s2_replay');pkg.__path__=[str(HERE/'helpers')];sys.modules['s2_replay']=pkg
import s2_replay.s2_reference as s2
from s2_replay.s1_reference import StrikerSwitch,Aircraft,is_escort_track
TABLE=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15)]
def main():
    dirs=sorted(glob.glob(str(ROOT/'experiments/2026-11-15_s1-confirmation/runs/*/job01/recovered/files/*/matches/*_S1a_normal')))
    assert len(dirs)==180
    frames=0;pitch={9000.:collections.Counter(),12000.:collections.Counter()};none=0;alts=[];cand=0;with_track=0;mismatch=0;matches_with_candidate=0
    for d in dirs:
        last={};switch={};any_c=False
        with lzma.open(d+'/s1_legal.jsonl.xz','rt') as f:
            for line in f:
                r=json.loads(line);dec=r['decision']
                inp=r['input'];own=inp['own'];t=inp['t']
                sw=switch.setdefault(own,StrikerSwitch(1))
                friends=[Aircraft(x['name'],tuple(x['p']),tuple(x['v']),x['ammo']) for x in inp['friends']]
                esc=Aircraft(inp['escort']['name'],tuple(inp['escort']['p']),tuple(inp['escort']['v']),0)
                enemies=[(tuple(e[0]),tuple(e[1])) for e in inp['enemies']]
                ref=sw.step(t,own,friends,esc,enemies,inp['own_mws'])
                if ref['intervenes']!=dec['intervenes'] or ref['mode']!=dec['mode']:mismatch+=1
                if not ref['intervenes']:continue
                frames+=1;me=next(x for x in friends if x.name==own);alt=-me.p[2];alts.append(alt)
                for hold in pitch:
                    idx=s2.pitch_index(TABLE,alt,hold)
                    if idx is None:none+=1
                    else:pitch[hold][idx]+=1
                if sw.memory is not None:
                    i=s2.escort_track_index(enemies,sw.escort_at(t),is_escort_track)
                    if i is not None:
                        with_track+=1
                        if s2.gap_allows(t,last.get(own)):last[own]=t;cand+=1;any_c=True
        matches_with_candidate+=any_c
    alts.sort();q=lambda p:alts[int(p*(len(alts)-1))]
    out=dict(status='replayed_open_loop_not_performance',matches=len(dirs),striker_intervention_frames=frames,S1_reference_mismatch_frames=mismatch,
        pitch_index_none=none,pitch_index_counts={str(int(h)):{str(k):v for k,v in sorted(c.items())} for h,c in pitch.items()},
        altitude_m_quantiles=dict(q10=q(.1),q25=q(.25),q50=q(.5),q75=q(.75),q90=q(.9)),
        frames_with_escort_track=with_track,shot_candidates_by_a_and_d_only=cand,matches_with_candidate=matches_with_candidate,
        note='(b) isLaunchableAt and (c) calcRNorm are native-only; candidates are an upper bound')
    save(HERE/'legal_replay.json',out);print(out)
if __name__=='__main__':main()
