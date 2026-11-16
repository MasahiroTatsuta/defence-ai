"""回収済みの公開パッチ全件（重複除去）で、終局までのstep数を集計する。読取り専用。"""
import json,glob,collections,os
ROOT='/Users/masahiro/dev/defence-ai/experiments'
rows={}
for f in glob.glob(ROOT+'/*public*/**/*.txt',recursive=True)+glob.glob(ROOT+'/*public*/**/*.json',recursive=True):
    try:j=json.load(open(f))
    except Exception:continue
    if not(isinstance(j,list) and j and isinstance(j[0],dict) and 'score' in j[0]):continue
    for r in j[1:]:rows.setdefault(json.dumps(r,sort_keys=True),r)
print('unique public matches',len(rows))
tu=collections.Counter(r['detail']['step_count'] for r in rows.values() if r['detail']['endReason']=='TIMEUP')
print('TIMEUP step_count',dict(tu))
hist=collections.Counter((r['result'],r['detail']['step_count']//50*50) for r in rows.values() if r['detail']['endReason']=='ELIMINATION')
for res in ('Win','Lose'):print(res,[(b,hist[(res,b)]) for b in range(0,1800,50) if hist[(res,b)]])
