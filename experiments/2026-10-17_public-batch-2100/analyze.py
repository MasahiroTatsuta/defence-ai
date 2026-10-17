"""新Public原本を保存し、既存の検査済み解析器で集計・H4全判断を再生する。stdlib。"""
import csv
import importlib.util
import itertools
import json
from collections import Counter
from decimal import Decimal,localcontext
from pathlib import Path
import shutil
import zipfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OLD=ROOT/'experiments/2026-10-16_seminar-and-public-review'
NAMES={'H4':'20261017_2100_h4_20261013_candidate.txt','L50':'20261017_2100_learner50_20261014_candidate.txt'}

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def main():
    an=load('public_base',OLD/'analyze_public.py');an.HERE=HERE
    diag=load('diagnosis_base',OLD/'diagnose_public.py')
    results={};rows=[];pairings={};sources={}
    with localcontext() as context:
        context.prec=60
        for agent,name in NAMES.items():
            src=Path.home()/'Downloads'/name;path=HERE/'recovered'/name;path.parent.mkdir(exist_ok=True)
            if path.exists() and path.read_bytes()!=src.read_bytes():raise ValueError('refuse raw overwrite')
            if not path.exists():shutil.copy2(src,path)
            oldname='20261017_0900_'+('h4_20261013_candidate..txt' if agent=='H4' else 'learner50_20261014_candidate.txt')
            results[agent],part=an.analyze(path,ROOT/'experiments/2026-10-17_public-batch-0900/recovered'/oldname)
            rows.extend(dict(agent=agent,**row) for row in part)
            data=an.read(path,True)[1:];red=[m for m in data if m['own']=='Red'];blue=[m for m in data if m['own']=='Blue']
            assert len(red)==len(blue)==5
            compatible=0
            for perm in itertools.permutations(blue):
                c=Counter('win' if s>Decimal('.5') else 'loss' if s<Decimal('.5') else 'draw'
                    for s in [(r['detail']['scores']['Red']+b['detail']['scores']['Blue'])/2 for r,b in zip(red,perm)])
                compatible+=all(c[k]==results[agent]['header_record_delta'][k] for k in ['win','loss','draw','nocontest'])
            float_compatible=near_tie=0
            for perm in itertools.permutations(blue):
                averaged=[(float(r['detail']['scores']['Red'])+float(b['detail']['scores']['Blue']))/2 for r,b in zip(red,perm)]
                near_tie+=any(abs(value-.5)<=1e-12 for value in averaged)
                c=Counter('win' if value>.5+1e-12 else 'loss' if value<.5-1e-12 else 'draw' for value in averaged)
                float_compatible+=all(c[k]==results[agent]['header_record_delta'][k] for k in ['win','loss','draw','nocontest'])
            pairings[agent]=dict(tested=120,compatible=compatible,decimal_exact_compatible=compatible,
                float_with_1e12_tie_tolerance_compatible=float_compatible,near_tie_pairings=near_tie,
                pair_ids_known=False,conclusion='compatibility only; aggregation cause unconfirmed; inspect tie rounding sensitivity')
        an.save(HERE/'summary.json',dict(status='raw_recovered_and_analyzed',batch_label='2026-10-17 21:00 (filename; not embedded)',agents=results,
            L50_minus_H4=results['L50']['public_score']-results['H4']['public_score'],aggregation_hypothesis=pairings,
            controlled_performance_samples_added=0,submission_or_weights_changed=False,server_simulator_version_verified=False))
    with (HERE/'matches.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with zipfile.ZipFile(ROOT/'submissions/h4_20261013_candidate.zip') as z:args,config=(json.loads(z.read(n)) for n in ['args.json','config.json'])
    summary,matches,aircraft=diag.diagnose(HERE/'recovered'/NAMES['H4'],args,config,'20261017_2100')
    an.save(HERE/'h4_diagnosis.json',dict(summary=summary,matches=matches,aircraft=aircraft))
    for name,data in [('h4_matches.csv',matches),('h4_aircraft.csv',aircraft)]:
        with (HERE/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    for file in ['analyze_public.py','diagnose_public.py']:sources[str((OLD/file).relative_to(ROOT))]=an.sha(OLD/file)
    an.save(HERE/'analysis_sources.json',sources)
    print('新Public20明細/H4全判断解析完了:',pairings)

if __name__=='__main__':main()
