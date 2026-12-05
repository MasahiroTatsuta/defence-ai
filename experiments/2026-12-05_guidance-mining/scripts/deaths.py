"""各試合の自軍の各機の撃墜時刻（legal の friends から消えた最初の deploy）を作る。"""
import json,lzma,glob,sys,re
out={}
for root in sys.argv[2:]:
    for d in sorted(glob.glob(root+'/**/matches/*',recursive=True)):
        if not glob.glob(d+'/s1_legal.jsonl.xz'):continue
        name=d.split('/')[-1];alive={};ts=[]
        with lzma.open(d+'/s1_legal.jsonl.xz','rt') as f:
            seen=set()
            for line in f:
                r=json.loads(line);t=r['input']['t']
                if t in seen:continue
                seen.add(t);ts.append(t)
                for fr in r['input']['friends']:alive.setdefault(fr['name'],[]).append(t)
        end=max(ts);death={}
        for n,tl in alive.items():
            last=max(tl);death[n]=None if last>=end else min(x for x in ts if x>last)
        out[name]=dict(end=end,death=death)
json.dump(out,open(sys.argv[1],'w'));print(len(out))
