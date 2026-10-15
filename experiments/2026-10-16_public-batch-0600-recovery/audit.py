"""原本/CSVと得点集計を別stdlib算術で照合。無効1件は得点集計へ入れない。"""
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'2026-10-15_public-batch-2100-recovery'
report=json.loads((HERE/'verification.json').read_text())
csv_rows=list(csv.DictReader((HERE/'matches.csv').open()))
result={}

def fingerprint(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

for agent,name in [('H4','h4_20261013_candidate.txt'),('L50','learner50_20261014_candidate.txt')]:
    p=HERE/'recovered'/name; raw=p.read_bytes();data=json.loads(raw)
    assert raw==(Path('/Users/masahiro/Downloads')/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report['agents'][agent]['raw_sha256']
    previous=json.loads((OLD/'recovered'/name).read_text())
    outcomes=Counter(v['result'] for v in data[1:])
    for k,v in report['agents'][agent]['detail_results'].items(): assert outcomes[k]==v
    normal=[v for v in data[1:] if v['result'] in ('Win','Lose','Draw') and not v['detail']['error']]
    values=[v['detail']['scores'][v['own']] for v in normal]
    avg=math.fsum(values)/len(values)
    se=math.sqrt(math.fsum((v-avg)**2 for v in values)/(len(values)*(len(values)-1)))
    assert math.isclose(avg,float(report['agents'][agent]['detail_mean_score']),rel_tol=0,abs_tol=1e-14)
    assert math.isclose(se,float(report['agents'][agent]['detail_score_sample_se']),rel_tol=0,abs_tol=1e-14)
    rows=[v for v in csv_rows if v['agent']==agent]
    assert len(rows)==len(data)-1
    for row,match in zip(rows,data[1:]):
        assert row['result']==match['result'] and row['own']==match['own']
        assert math.isclose(float(row['own_score']),match['detail']['scores'][match['own']],abs_tol=1e-14)
        assert (row['included_score_statistics']=='True')==(match in normal)
    for m in data[1:]:
        if m['result']=='NoContest':
            assert m['detail']['error'] and m['detail']['step_count']==0
            assert m['detail']['endReason']=='NOTYET' and m['detail']['numAlives']=={}
            assert sum(m['detail']['scores'].values())==0
            assert all(not v for v in m['detail']['logs'].values())
    oldprints=[fingerprint(v) for v in previous[1:]];newprints=[fingerprint(v) for v in data[1:]]
    overlap=[dict(previous=i+1,current=j+1) for i,a in enumerate(oldprints) for j,b in enumerate(newprints) if a==b]
    delta={k:data[0]['record'][k]-previous[0]['record'][k] for k in data[0]['record']}
    result[agent]=dict(valid_scored_details=len(values),unscored_details=len(data)-1-len(values),mean=avg,se=se,
        header_record_delta=delta,identical_complete_detail_records=overlap,
        current_detail_fingerprints=newprints,previous_detail_fingerprints=oldprints)
summary=dict(status='independently_verified',agents=result,raw_files=2,total_raw_bytes=sum(p.stat().st_size for p in (HERE/'recovered').glob('*.txt')),
    h4_nocontest_count=1,unique_matches_not_guaranteed_by_fingerprints=True,
    cause_or_responsible_side_not_available=True,controlled_performance_samples_added=0)
(HERE/'independent_audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({a:{k:v for k,v in r.items() if 'fingerprint' not in k} for a,r in result.items()},ensure_ascii=False))
