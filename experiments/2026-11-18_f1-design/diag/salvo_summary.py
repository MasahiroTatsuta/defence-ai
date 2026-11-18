"""missiles_v110.json.gz の集計：標的の種類・重ね撃ち（味方の弾がすでに同じ標的へ飛んでいる発射）・アスペクト別の命中率と、
規則ごとの粗い試算（勝った試合で、その規則が止める発射を取り除き、ほかの発射・命中は変わらないと仮定）。背景診断のみ。"""
import collections,gzip,json
from pathlib import Path
HERE=Path(__file__).resolve().parent


def rate(s):return sum(m['hit_target'] for m in s)/len(s) if s else float('nan')


def main():
    D=json.loads(gzip.decompress((HERE/'missiles_v110.json.gz').read_bytes()));M=D['missiles']
    for var in ('R0','C0'):
        own=[m for m in M if m['own'] and m['variant']==var]
        print(f'== {var}: own missiles {len(own)}, matches {sum(x["variant"]==var for x in D["matches"])}')
        for role in ('escort','fighter'):
            s=[m for m in own if m['role']==role]
            first=[m for m in s if m.get('inflight_same_target',0)==0];follow=[m for m in s if m.get('inflight_same_target',0)>=1]
            print(f'  {role}: n {len(s)} hit {rate(s):.3f} | first-in-flight n {len(first)} hit {rate(first):.3f} | follow-up n {len(follow)} hit {rate(follow):.3f}'
                  f' | target killed by another missile {sum(m["target_killed_by_other"] for m in s)/len(s):.3f}')
            for k in (1,2,3):
                x=[m for m in s if (m.get('inflight_same_target',0)==k if k<3 else m.get('inflight_same_target',0)>=3)]
                print(f'    in-flight same-target {k}{"+" if k==3 else ""}: n {len(x)} hit {rate(x):.3f}')
        f=[m for m in own if m['role']=='fighter' and 'aspect' in m]
        for lo,hi in ((0,45),(45,90),(90,135),(135,181)):
            x=[m for m in f if lo<=m['aspect']<hi];print(f'  fighter aspect {lo}-{hi}: n {len(x)} hit {rate(x):.3f}')
        fu=[m for m in f if m.get('inflight_same_target',0)>=1]
        print(f'  fighter follow-ups: blockers all MEMORY {sum(all(x=="MEMORY" for x in m["inflight_modes"]) for m in fu)}, '
              f'same shooter only {sum(all(m["inflight_by_same_shooter"]) for m in fu)} hit {rate([m for m in fu if all(m["inflight_by_same_shooter"])]):.3f}, '
              f'other shooters only {sum(not any(m["inflight_by_same_shooter"]) for m in fu)} hit {rate([m for m in fu if not any(m["inflight_by_same_shooter"])]):.3f}')
        by=collections.defaultdict(list)
        for m in own:by[m['card']].append(m)
        wins=[x['card'] for x in D['matches'] if x['variant']==var and x['win']]
        print(f'  wins {len(wins)}: missiles alive at the end of won matches {sum(m["alive_at_end"] for c in wins for m in by[c])} '
              f'(escort {sum(m["alive_at_end"] and m["role"]=="escort" for c in wins for m in by[c])})')
        kidx=collections.Counter()
        for c in wins:
            k=[m for m in sorted(by[c],key=lambda m:m['t']) if m['role']=='escort' and m['hit_target']]
            if k:kidx[min(k[0].get('inflight_same_target',0),3)]+=1
        print(f'  escort-kill missile in-flight index in wins: {dict(sorted(kidx.items()))}')
        fi=lambda m:m.get('inflight_same_target',0)
        rules={'none':lambda m:False,
               'A: fighter follow-ups':lambda m:m['role']=='fighter' and fi(m)>=1,
               'B: A + escort 3rd+':lambda m:(m['role']=='fighter' and fi(m)>=1) or (m['role']=='escort' and fi(m)>=2),
               'C: all follow-ups':lambda m:fi(m)>=1,
               'D: A + cold fighter (aspect>90)':lambda m:m['role']=='fighter' and (fi(m)>=1 or m.get('aspect',0)>90),
               'cold fighter only':lambda m:m['role']=='fighter' and m.get('aspect',0)>90}
        base=None
        for name,rule in rules.items():
            L=H=Hf=0;lost=0
            for c in wins:
                keep=[m for m in by[c] if not rule(m)];L+=len(keep);H+=sum(m['hit_target'] for m in keep)
                Hf+=sum(m['hit_target'] and m['role']=='fighter' for m in keep)
                lost+=not any(m['hit_target'] and m['role']=='escort' for m in keep)
            hr=H/L
            if base is None:base=hr
            print(f'  {name:32s} launches/win {L/len(wins):5.2f} hit rate {hr:.3f} (win score {0.3*(hr-base):+.3f}) '
                  f'fighter kills/win {Hf/len(wins):.2f} wins without the escort-kill missile {lost}')


if __name__=='__main__':main()
