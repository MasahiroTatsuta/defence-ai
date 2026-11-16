"""11/16回収の公開パッチ（S1aと同日再投稿のR0）の掲載明細を、勝敗ごとにstep数で並べる。読取り専用。"""
import json,glob
ROOT='/Users/masahiro/dev/defence-ai/experiments/2026-11-16_public-compare-patch/recovered'
rows={}
for f in sorted(glob.glob(ROOT+'/*.txt')):
    j=json.load(open(f));kind='S1a' if 's1a' in f else 'R0'
    for r in j[1:]:rows[json.dumps(r,sort_keys=True)]=(kind,r)
for kind in ('S1a','R0'):
    for res in ('Win','Lose'):
        st=sorted(r['detail']['step_count'] for k,r in rows.values() if k==kind and r['result']==res)
        print(kind,res,len(st),st,'| 350-600 steps:',sum(350<=x<=600 for x in st),'| <=300 steps:',sum(x<=300 for x in st))
