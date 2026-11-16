"""発射・高度・速度の詳細（stdlibのみ、読取り専用）。"""
import json,lzma,glob,sys,math
ROOT='/Users/masahiro/dev/defence-ai/experiments'
def h(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def is_escort(p,v):
    sp=math.hypot(v[0],v[1]);return 105000<=p[0]<=155000 and abs(-p[2]-10000)<=500 and 180<=sp<=330
dirs=sorted(glob.glob(ROOT+'/2026-11-15_s1-confirmation/runs/*/job01/recovered/files/*/matches/*'))+sorted(glob.glob(ROOT+'/2026-11-15_s1-exploration/runs/*/job01/recovered/files/*/matches/*'))
launches=[];kin={};tgt=[]
for d in dirs:
    card=json.load(open(d+'/card.json'))
    vr=json.load(open(d+'/0/validation_results.json'));det=vr['details']['0'];own=vr['own']
    S=det['scores'][own];t_end=(det['step_count']-1)*3
    with lzma.open(d+'/s1_legal.jsonl.xz','rt') as f:
        for l in f:
            r=json.loads(l);inp=r['input'];t=inp['t'];me=next(x for x in inp['friends'] if x['name']==inp['own'])
            alt=-me['p'][2];sp=math.hypot(me['v'][0],me['v'][1]);vz=-me['v'][2]
            # kinematics table: level-ish flight
            if abs(vz)<15 and t>=60:
                k=(int(alt//1000),);a=kin.setdefault(k[0],[]);a.append(round(sp))
            en=inp['enemies'];esc=[i for i,e in enumerate(en) if is_escort(e[0],e[1])]
            ti=r['applied_action']['target']-1
            d_esc=h(me['p'],en[esc[0]][0]) if esc else None
            is_striker=r['decision'].get('mode') in ('STRIKE','SEARCH','R0_EVADE')
            if esc and d_esc<120000:
                tgt.append((card['variant'],int(is_striker),round(d_esc/1000),round(alt),int(ti in esc),int(ti>=0),r['applied_action']['shotThreshold'],int(bool(r.get('launch_flag'))),len(en),int(bool(inp['own_mws']))))
            if r.get('launch_flag') and 0<=ti<len(en):
                e=en[ti];launches.append(dict(card=card['card_id'],variant=card['variant'],t=t,to_end=t_end-t,S=S,esc=int(ti in esc),d=round(h(me['p'],e[0])),alt=round(alt),spd=round(sp),vz=round(vz),talt=round(-e[0][2]),striker=int(is_striker),thr=r['applied_action']['shotThreshold']))
json.dump(dict(launches=launches,kin={k:sorted(v) for k,v in kin.items()},tgt=tgt),open(sys.argv[1],'w'))
print(len(launches),len(tgt))
