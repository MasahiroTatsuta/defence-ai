"""新しいH4の20明細を全フレーム解析。NN/ASRC/重みの読込みなし。"""
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path): return json.loads(path.read_bytes())
def save(path,value): path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def diagnose(path,args,config,batch):
    matches = read(path)[1:]; aircraft = []; result = []; decisions = 0
    def eligible(t):
        return t[0]>.5 and int(t[4])>0 and t[5]<=args['shotThreshold'] and t[2]<=args['fireRangeEscortedKm']
    for index,m in enumerate(matches,1):
        d = m['detail']; logs = d['logs']
        assert not d['error'] and m['result'] in ('Win','Lose','Draw')
        obs,actions,infos = (logs[k] for k in ('observations','actions','infos'))
        times = [o['ptime'] for o in obs]
        assert times and times==sorted(set(times))==[a['ptime'] for a in actions]==[i['ptime'] for i in infos]
        grouped = defaultdict(list)
        for o,a in zip(obs,actions):
            assert set(o['data'])==set(a['data'])
            for port,value in o['data'].items():
                act = a['data'][port]; number = int(value['own'][8]); assert number in (1,2,3,4)
                target = 0
                if value['threat'][0]<.5:
                    if eligible(value['escorted']): target = int(value['escorted'][4])
                    else:
                        t = value['enemy']
                        if t[0]>.5 and int(t[4])>0 and t[5]<=args['shotThreshold'] and t[2]<=args['fireRangeFighterKm']: target=int(t[4])
                assert act['target']==target, 'submitted H4 target rule mismatch'
                for key,table in (('turn','turnTable'),('speed','speedTable'),('alt','altTable')):
                    assert type(act[key]) is int and 0<=act[key]<len(config[table])
                grouped[number].append((o['ptime'],value,act)); decisions+=1
        assert set(grouped)=={1,2,3,4}
        per_match = []
        for number,series in sorted(grouped.items()):
            decreases=[]
            for prior,current in zip(series,series[1:]):
                assert current[1]['own'][9]<=prior[1]['own'][9]
                if current[1]['own'][9]<prior[1]['own'][9]:
                    assert current[0]-prior[0]==config['interval']['step']
                    decreases.append((prior,current))
            ready = [x for x in series if eligible(x[1]['escorted']) and x[1]['own'][9]>0 and x[1]['threat'][0]<.5]
            row = dict(batch=batch,match=index,result=m['result'],own=m['own'],aircraft=number,
                role='outer' if number in (1,4) else 'central',samples=len(series),
                first_time=series[0][0],last_time=series[-1][0],last_match_sample=times[-1],
                disappeared=series[-1][0]<times[-1],last_observed_ammo=series[-1][1]['own'][9],
                ammo_decrease=sum(p[1]['own'][9]-c[1]['own'][9] for p,c in decreases),
                estimated_escort_ready_frames=len(ready),first_escort_ready=ready[0][0] if ready else None,
                mws_frames=sum(x[1]['threat'][0]>.5 for x in series),
                target_requests=sum(x[2]['target']>0 for x in series))
            aircraft.append(row); per_match.append(row)
        bynum = {r['aircraft']:r for r in per_match}
        result.append(dict(batch=batch,match=index,own=m['own'],result=m['result'],own_survivors=d['numAlives'][m['own']],
            central_both_disappear=all(bynum[i]['disappeared'] for i in (2,3)),
            outer_without_observed_launch=any(bynum[i]['ammo_decrease']==0 for i in (1,4)),
            no_estimated_escort_ready=not any(r['estimated_escort_ready_frames'] for r in per_match)))
    losses = [r for r in result if r['result']=='Lose']
    summary = dict(batch=batch,source_sha256=sha(path),decisions=decisions,target_rule_mismatches=0,losses=len(losses),
        patterns={k:[r['match'] for r in losses if r[k]] for k in ('central_both_disappear','outer_without_observed_launch','no_estimated_escort_ready')},
        own_at_most_two=[r['match'] for r in losses if r['own_survivors']<=2])
    return summary,result,aircraft


def main():
    archive = ROOT/'submissions/h4_20261013_candidate.zip'
    assert sha(archive)=='7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5'
    with zipfile.ZipFile(archive) as z: args,config = (json.loads(z.read(n)) for n in ('args.json','config.json'))
    summaries = []; matches = []; aircraft = []
    for batch in ('1500','2100'):
        path = HERE/f'public/{batch}/recovered/20261016_{batch}_h4_20261013_candidate.txt'
        summary,m,a = diagnose(path,args,config,batch); summaries.append(summary); matches+=m; aircraft+=a
    save(HERE/'public/h4_diagnosis.json',dict(batches=summaries,matches=matches,aircraft=aircraft,
        limitations=['disappearance is not a verified death time','estimated escort identity/native launchability/hits are unverified',
                     'final ammo decrease can be outside the last own observation','Public cases are not controlled or known unique'],
        h4_zip_sha256=sha(archive),native_runs=0))
    for name,data in [('h4_matches.csv',matches),('h4_aircraft.csv',aircraft)]:
        with (HERE/'public'/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
    print(json.dumps(summaries,ensure_ascii=False))


if __name__=='__main__': main()
