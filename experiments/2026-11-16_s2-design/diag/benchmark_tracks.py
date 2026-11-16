"""S1a実ZIP7の7戦で、自軍が観測した相手戦闘機の航跡（護衛判定を通るものを除く、t>=90秒、上下速度15m/s未満）の高度と水平速度。読取り専用。
BenchMarkは高度12,000mを保って飛ぶので、高高度を保ったときの速度の目安になる（機体と速度倍率は自軍機と別）。"""
import json,lzma,glob,math,collections
ROOT='/Users/masahiro/dev/defence-ai/experiments/2026-11-15_s1a-zip7'
def qs(x,ps=(.1,.25,.5,.75,.9)):
    x=sorted(x);return [round(x[int(p*(len(x)-1))]) for p in ps] if x else None
for f in sorted(glob.glob(ROOT+'/runs/*/job01/recovered/files/*/matches/*/s1_legal.jsonl.xz')):
    name=f.split('/')[-2];bands=collections.defaultdict(list);alts=[]
    with lzma.open(f,'rt') as fh:
        for l in fh:
            r=json.loads(l)
            if r['input']['t']<90:continue
            for p,v in r['input']['enemies']:
                alt=-p[2];sp=math.hypot(v[0],v[1])
                if 105000<=p[0]<=155000 and abs(alt-10000)<=500 and 180<=sp<=330:continue
                if abs(v[2])<15:bands[int(alt//2000)*2].append(sp);alts.append(alt)
    print(name,'level enemy-track frames',len(alts),'alt q10..q90',qs(alts))
    for b in sorted(bands):
        if len(bands[b])>=30:print('   alt band',b,'-',b+2,'km n',len(bands[b]),'speed q10..q90',qs(bands[b]))
