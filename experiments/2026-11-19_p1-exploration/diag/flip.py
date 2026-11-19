"""P1探索の診断（判定後、新対戦0）：同じseed・色のS1a/P1の組で、最初に差し替えた時刻と、その後の自軍機の喪失順を並べる。"""
import json,lzma,math,sys
from pathlib import Path
plan=json.load(open('plan.json'))
IDX={}
for job in plan['jobs']:
    rep=json.load(open(f"accepted/{job['id']}.json"))
    for c,ch in zip(job['cards'],rep['checks']):
        IDX[(c['block'],c['opponent'],c['color'],c['seed'],c['variant'],c.get('slot'))]=(c,ch,Path(rep['output_root'])/'matches'/c['card_id'])
def rows(p):
    with lzma.open(p/'s1_legal.jsonl.xz','rt') as f:return [json.loads(l) for l in f]
def timeline(rs):
    last={};strikers=None;first_eng=None;eng=[]
    for r in rs:
        t=r['input']['t'];strikers=r['decision'].get('strikers') or strikers
        for f in r['input']['friends']:last[f['name']]=max(last.get(f['name'],0),t)
        p=r['decision'].get('p1')
        if p and p['applied']:
            eng.append((t,r['input']['own'],p['track_index']))
            if first_eng is None:first_eng=t
    return last,strikers,first_eng,eng
def summary(key):
    out={}
    for v in ('S1a','P1'):
        c,ch,p=IDX[key[:4]+(v,'S')];rs=rows(p);last,st,fe,eng=timeline(rs)
        vr=json.load(open(p/'0/validation_results.json'))['details']['0']
        out[v]=dict(score=ch['scores'][key[2]],end=vr['diagnostics']['spent_time'],last=last,strikers=st,first_engage=fe,engaged=eng,rows=rs)
    return out
if __name__=='__main__':
    for s in map(int,sys.argv[1:]):
        o=summary(('G','A25','Blue',s))
        a,b=o['S1a'],o['P1']
        # 最初に行が食い違う時刻
        ka={(r['input']['t'],r['input']['own']):r['applied_action'] for r in a['rows']}
        div=min((r['input']['t'] for r in b['rows'] if ka.get((r['input']['t'],r['input']['own']))!=r['applied_action']),default=None)
        print(f"seed {s}: S1a {a['score']:.3f}@{a['end']} P1 {b['score']:.3f}@{b['end']} striker {b['strikers']} first_engage {b['first_engage']} first_diff {div}")
        for v in ('S1a','P1'):print('  ',v,'last seen',{k.split('/')[1]:t for k,t in sorted(o[v]['last'].items(),key=lambda x:x[1])})
        e=b['engaged'];print('   engaged rows by fighter',{n.split('/')[1]:sum(1 for x in e if x[1]==n) for n in {x[1] for x in e}},'t range',e[0][0] if e else None,e[-1][0] if e else None)
