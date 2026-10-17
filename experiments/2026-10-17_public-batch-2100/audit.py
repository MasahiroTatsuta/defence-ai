"""別のfloat演算と原本走査でPublic集計・H4の全標的判断を照合する。"""
from collections import Counter
from decimal import Decimal
import csv
import hashlib
import json
import math
from pathlib import Path
import zipfile
import subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())

def main():
    report=read(HERE/'summary.json');rows=list(csv.DictReader((HERE/'matches.csv').open()));assert len(rows)==20
    decisions=0;raw_bytes=0;source_present={}
    initial=json.loads(subprocess.check_output(['git','show','b9a22a29:experiments/2026-10-17_public-batch-2100/summary.json'],cwd=ROOT))
    with zipfile.ZipFile(ROOT/'submissions/h4_20261013_candidate.zip') as z:args=json.loads(z.read('args.json'))
    for agent,item in report['agents'].items():
        path=HERE/item['raw_path'];source=Path(item['source_path']);source_present[agent]=source.exists()
        if source.exists():assert path.read_bytes()==source.read_bytes()
        else:assert item['sha256']==initial['agents'][agent]['sha256'] and sha(path)==item['sha256']
        assert sha(path)==item['sha256'] and path.stat().st_size==item['bytes'];raw_bytes+=item['bytes']
        data=read(path);head,matches=data[0],data[1:];assert len(matches)==10
        assert head['record']==item['header_record'] and Counter(m['result'] for m in matches)==Counter({k:v for k,v in item['detail_results'].items() if v})
        score=[m['detail']['scores'][m['own']] for m in matches if not m['detail']['error'] and m['result']!='NoContest']
        mean=math.fsum(score)/len(score);se=math.sqrt(math.fsum((s-mean)**2 for s in score)/(len(score)*(len(score)-1)))
        assert math.isclose(mean,float(item['mean_score']),abs_tol=1e-15) and math.isclose(se,float(item['se']),abs_tol=1e-15)
        assert not any(m['detail']['error'] for m in matches)
        exact=json.loads(path.read_bytes(),parse_float=Decimal)[0]
        assert exact['score']==Decimal(item['public_score']) and exact['score']-Decimal(item['previous_public_score'])==Decimal(item['public_delta'])
        if agent=='L50':assert all(m['detail']['logs']=={} for m in matches);continue
        for match in matches:
            logs=match['detail']['logs']
            assert [o['ptime'] for o in logs['observations']]==[a['ptime'] for a in logs['actions']]
            for obs,actions in zip(logs['observations'],logs['actions']):
                for port,o in obs['data'].items():
                    expected=0
                    if o['threat'][0]<.5:
                        for field,limit in [('escorted',args['fireRangeEscortedKm']),('enemy',args['fireRangeFighterKm'])]:
                            t=o[field]
                            if t[0]>.5 and int(t[4])>0 and t[5]<=args['shotThreshold'] and t[2]<=limit:
                                expected=int(t[4]);break
                    assert actions['data'][port]['target']==expected;decisions+=1
    assert decisions==read(HERE/'h4_diagnosis.json')['summary']['decisions']
    for name,pin in read(HERE/'analysis_sources.json').items():assert sha(ROOT/name)==pin
    verified=dict(status='passed',raw_files=2,raw_bytes=raw_bytes,details=20,errors=0,h4_target_decisions=decisions,
        independent_statistics=True,source_bytes_sha_verified=True,source_initial_copy_verified_at_commit='b9a22a29',download_sources_currently_present=source_present,controlled_performance_samples_added=0)
    (HERE/'audit.json').write_text(json.dumps(verified,ensure_ascii=False,indent=2)+'\n');print(verified)

if __name__=='__main__':main()
