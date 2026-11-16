"""高度を保って水平に飛び続けた区間（連続30秒以上）の速度を、同じ機体の低高度の速度と比べる。読取り専用。
対象はS1探索240＋S1a追試360の自軍側の合法入力。"""
import json,lzma,glob,math
ROOT='/Users/masahiro/dev/defence-ai/experiments'
dirs=sorted(glob.glob(ROOT+'/2026-11-15_s1-confirmation/runs/*/job01/recovered/files/*/matches/*'))+sorted(glob.glob(ROOT+'/2026-11-15_s1-exploration/runs/*/job01/recovered/files/*/matches/*'))
def qs(x,ps=(.1,.25,.5,.75,.9)):
    x=sorted(x);return [round(x[int(p*(len(x)-1))],3) for p in ps] if x else None
segs=[];accel=[]
for d in dirs:
    per={}
    with lzma.open(d+'/s1_legal.jsonl.xz','rt') as f:
        for l in f:
            r=json.loads(l);inp=r['input'];me=next(x for x in inp['friends'] if x['name']==inp['own'])
            per.setdefault(inp['own'],[]).append((inp['t'],-me['p'][2],math.hypot(me['v'][0],me['v'][1]),-me['v'][2],math.atan2(me['v'][1],me['v'][0])))
    for n,s in per.items():
        lo=sorted(x[2] for x in s if x[1]<3000 and abs(x[3])<15 and x[0]>=180)
        if len(lo)<20:continue
        lo90=lo[int(.9*(len(lo)-1))]
        # 連続区間：高度6km以上・|上下速度|<15m/s・進行方向の変化が1stepで5度未満
        run=[]
        def flush():
            if len(run)>=11:  # 30秒以上
                segs.append(dict(dur=run[-1][0]-run[0][0],alt=sum(x[1] for x in run)/len(run),v_first=run[0][2],v_last=run[-1][2],v_max=max(x[2] for x in run),t0=run[0][0],lo90=lo90,
                                 last10_gain=run[-1][2]-run[-4][2]))
        prev=None
        for x in s:
            ok=x[1]>=6000 and abs(x[3])<15
            if ok and prev is not None and x[0]-prev[0]==3 and abs((x[4]-prev[4]+math.pi)%(2*math.pi)-math.pi)<math.radians(5):
                run.append(x)
            else:
                flush();run=[x] if ok else []
            prev=x
        flush()
print('aircraft-level sustained high segments (>=30s, alt>=6km, level, straight):',len(segs))
if segs:
    print(' duration s',qs([s['dur'] for s in segs]),'alt',qs([s['alt'] for s in segs]),'t0',qs([s['t0'] for s in segs]))
    print(' v_first',qs([s['v_first'] for s in segs]),'v_last',qs([s['v_last'] for s in segs]),'v_max',qs([s['v_max'] for s in segs]))
    print(' ratio v_last/lo90',qs([s['v_last']/s['lo90'] for s in segs]),'ratio v_max/lo90',qs([s['v_max']/s['lo90'] for s in segs]))
    print(' speed change over the last 9 s of the segment (m/s)',qs([s['last10_gain'] for s in segs]))
    long=[s for s in segs if s['dur']>=60]
    print(' segments >=60s:',len(long),'ratio v_last/lo90',qs([s['v_last']/s['lo90'] for s in long]) if long else None,'last 9s gain',qs([s['last10_gain'] for s in long]) if long else None,'alt',qs([s['alt'] for s in long]) if long else None)
