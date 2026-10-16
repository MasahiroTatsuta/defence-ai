"""15/21時のPublic原票をDecimalで検査。ヘッダと明細を別々に記録。"""
from collections import Counter
import csv
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = ROOT/'experiments/2026-10-16_public-batch-0600-recovery'
NAMES = dict(H4='h4_20261013_candidate',L50='learner50_20261014_candidate')


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path,decimal=False):
    def reject(v): raise ValueError(v)
    return json.loads(path.read_bytes(),parse_float=Decimal if decimal else float,parse_constant=reject)
def save(path,value): path.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str,allow_nan=False)+'\n')
def fingerprints(matches):
    return [hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest() for m in matches]
def outcomes(matches):
    count = Counter(m['result'] for m in matches)
    return {k:count[k] for k in ('Win','Lose','Draw','NoContest')}


def analyze(path,previous):
    source = Path.home()/'Downloads'/path.name
    assert path.read_bytes() == source.read_bytes()
    data = read(path,True); header,matches = data[0],data[1:]
    rows = []; scores = []
    for index,m in enumerate(matches,1):
        own,result,d = m['own'],m['result'],m['detail']
        assert own in ('Red','Blue') and result in ('Win','Lose','Draw','NoContest')
        assert type(d['error']) is bool
        score = d['scores'][own]; total = sum(d['scores'].values())
        assert all(0 <= s <= 1 for s in d['scores'].values())
        valid = result != 'NoContest' and not d['error']
        if valid:
            assert abs(total-1) < Decimal('1e-14')
            assert (result=='Win' and score>Decimal('.5')) or (result=='Lose' and score<Decimal('.5')) or (result=='Draw' and score==Decimal('.5'))
            scores.append(score)
        lengths = {k:len(d['logs'][k]) if k in d['logs'] else None for k in ('observations','actions','infos')}
        assert len({v for v in lengths.values() if v is not None}) <= 1
        rows.append(dict(detail=index,own=own,result=result,own_score=score,included=valid,error=d['error'],
            endReason=d['endReason'],own_num_alives=d['numAlives'].get(own),
            enemy_num_alives=d['numAlives'].get('Blue' if own=='Red' else 'Red'),
            step_count=d['step_count'],finishedTime_as_logged=d['finishedTime'],**{k+'_entries':v for k,v in lengths.items()}))
    n = len(scores); mean = sum(scores)/n if n else None
    se = (sum((s-mean)**2 for s in scores)/(n*(n-1))).sqrt() if n>1 else None
    c = outcomes(matches)
    comparable = dict(win=c['Win'],loss=c['Lose'],draw=c['Draw'],nocontest=c['NoContest'])
    oldprints = fingerprints(read(previous)[1:]); newprints = fingerprints(read(path)[1:])
    overlap = [dict(previous=i+1,current=j+1) for i,a in enumerate(oldprints) for j,b in enumerate(newprints) if a==b]
    oldhead = read(previous,True)[0]
    delta = {k:header['record'][k]-oldhead['record'][k] for k in header['record']}
    result = dict(source_path=str(source),raw_path=str(path.relative_to(HERE)),bytes=path.stat().st_size,sha256=sha(path),
        public_score=header['score'],previous_public_score=oldhead['score'],public_delta=header['score']-oldhead['score'],
        header_record=header['record'],header_total=sum(header['record'].values()),header_record_delta=delta,
        header_matches_details=header['record']==comparable,detail_results=c,detail_count=len(matches),
        scored_details=n,mean_score=mean,se=se,errors=sum(m['detail']['error'] for m in matches),
        by_color={color:outcomes([m for m in matches if m['own']==color]) for color in ('Red','Blue')},
        end_reasons=dict(Counter(m['detail']['endReason'] for m in matches)),
        loss_survivors=[m['detail']['numAlives'].get(m['own']) for m in matches if m['result']=='Lose' and not m['detail']['error']],
        empty_logs=sum(not m['detail']['logs'] for m in matches),complete_detail_overlap=overlap,
        fingerprints=newprints,previous_raw_sha256=sha(previous),unique_matches_verifiable=False)
    return result,rows


def main():
    all_results = {}; all_rows = []
    with localcontext() as ctx:
        ctx.prec = 60
        for batch in ('1500','2100'):
            agents = {}
            for agent,name in NAMES.items():
                path = HERE/f'public/{batch}/recovered/20261016_{batch}_{name}.txt'
                previous = PREVIOUS/f'recovered/{name}.txt' if batch=='1500' else HERE/f'public/1500/recovered/20261016_1500_{name}.txt'
                agents[agent],rows = analyze(path,previous)
                all_rows += [dict(batch=batch,agent=agent,**row) for row in rows]
            all_results[batch] = dict(batch_label=f'2026-10-16 {batch[:2]}:00 (user/filename)',
                agents=agents,L50_minus_H4=agents['L50']['public_score']-agents['H4']['public_score'])
        report = dict(status='raw_recovered_and_analyzed',batches=all_results,
            batch_times_embedded=False,old_published_time_for_afternoon='13:00; current 15:00 label not independently verified',
            detail_rows=len(all_rows),unique_matches_verifiable=False,controlled_performance_samples_added=0,
            simulator_runs=0,agent_or_weights_or_zip_changed=False)
        save(HERE/'public/summary.json',report)
        with (HERE/'public/matches.csv').open('w',newline='') as f:
            w = csv.DictWriter(f,fieldnames=list(all_rows[0]),lineterminator='\n'); w.writeheader(); w.writerows(all_rows)
        print(json.dumps({batch:{a:{k:v for k,v in data.items() if k in ('public_score','public_delta','header_record','header_record_delta','detail_results','errors','loss_survivors','mean_score','se','complete_detail_overlap')} for a,data in r['agents'].items()} for batch,r in all_results.items()},ensure_ascii=False,default=str))


if __name__ == '__main__': main()
