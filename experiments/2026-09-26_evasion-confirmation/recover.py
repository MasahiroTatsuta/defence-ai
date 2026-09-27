"""保存版6を原本照合し、事前固定したseed単位SEを別計算で検証。標準ライブラリのみ。"""
import ast
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREVIOUS=ROOT/'experiments/2026-09-25_guard-comparison'
ARCHIVE=PREVIOUS/'recovered/guard_compare_20260925T094145Z_e8ae40'
sys.path.extend([str(PREVIOUS),str(ROOT/'experiments/2026-09-24_h4-trace'),str(ARCHIVE/'helpers')])
from check_outputs import check_outputs,check_anchor,check_pair
from check_result import check_result
from analyze import analyze
BASELINE='c55956f'


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def codes(nb):return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']
def save(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def independent_statistics(rows,report):
    """Notebookのanalyze/estimateを使わず、原本から読んだ得点の和と偏差平方和で計算。"""
    grid={(r['variant'],r['seed'],r['color']):r for r in rows if r['phase']=='evaluation'}
    seeds=list(range(26092601,26092621))
    assert len(grid)==80
    def estimate(values):
        n=len(values);mean=math.fsum(values)/n
        return dict(n=n,mean=mean,se=math.sqrt(math.fsum((v-mean)**2 for v in values)/(n-1)/n))
    def equal(actual,expected):
        for k,v in actual.items():assert math.isclose(v,expected[k],rel_tol=1e-12,abs_tol=1e-12),(k,v,expected[k])
    groups={}
    for variant in ('A','C'):
        values=[(grid[variant,s,'Red']['score']+grid[variant,s,'Blue']['score'])/2 for s in seeds]
        stats=estimate(values);equal(stats,report['groups'][variant])
        selected=[r for (v,s,c),r in grid.items() if v==variant]
        extra=dict(matches=len(selected),outcomes=dict(Counter(r['outcome'] for r in selected)),
            escort_losses=sum(not r['own_escort_alive'] for r in selected),fighter_losses=sum(4-r['own_fighters_alive'] for r in selected))
        assert all(report['groups'][variant][k]==v for k,v in extra.items())
        groups[variant]=dict(**stats,**extra,fighter_survivor_histogram=dict(Counter(str(r['own_fighters_alive']) for r in selected)),
            per_color={c:dict(**estimate([grid[variant,s,c]['score'] for s in seeds]),
                outcomes=dict(Counter(grid[variant,s,c]['outcome'] for s in seeds))) for c in ('Red','Blue')})
    differences=[math.fsum(grid['C',s,c]['score']-grid['A',s,c]['score'] for c in ('Red','Blue'))/2 for s in seeds]
    primary=estimate(differences);equal(primary,report['primary'])
    sides={c:estimate([grid['C',s,c]['score']-grid['A',s,c]['score'] for s in seeds]) for c in ('Red','Blue')}
    for c in sides:equal(sides[c],report['side_differences'][c])
    flags=[c for c in ('Red','Blue') if sides[c]['se']>0 and sides[c]['mean']<=-2*sides[c]['se']]
    delta,se=primary['mean'],primary['se']
    if se==0 or any(r['se']==0 and r['mean']<0 for r in sides.values()):decision='pending_zero_se'
    elif delta>0 and delta>=2*se:decision='pending_side_regression' if flags else 'candidate_pending_recovery'
    elif delta<0 and delta<=-2*se:decision='worse'
    else:decision='inconclusive'
    assert report['primary']['decision']==decision and report['primary']['side_regression_flags']==flags
    assert math.isclose(delta/se,report['primary']['delta_over_se'],rel_tol=1e-12)
    for s,d in zip(seeds,differences):assert math.isclose(d,report['primary']['seed_differences'][str(s)],abs_tol=1e-12)
    transitions=Counter();paired_scores=Counter();escort_changes=Counter();details=[]
    for s in seeds:
        for c in ('Red','Blue'):
            a,b=grid['A',s,c],grid['C',s,c]
            transitions[a['outcome']+' -> '+b['outcome']]+=1
            d=b['score']-a['score'];paired_scores['C_better' if d>0 else 'C_worse' if d<0 else 'equal']+=1
            escort_changes[str(a['own_escort_alive'])+' -> '+str(b['own_escort_alive'])]+=1
            details.append(dict(seed=s,color=c,score_difference=d,A_score=a['score'],C_score=b['score'],
                A_outcome=a['outcome'],C_outcome=b['outcome'],A_fighters_alive=a['own_fighters_alive'],C_fighters_alive=b['own_fighters_alive']))
    return dict(groups=groups,primary=dict(**primary,delta_over_se=delta/se,decision=decision,side_regression_flags=flags),
        side_differences=sides,seed_signs=dict(Counter('C_better' if d>0 else 'C_worse' if d<0 else 'equal' for d in differences)),
        outcome_transitions=dict(transitions),paired_score_signs=dict(paired_scores),escort_transitions=dict(escort_changes),paired_details=details)


def main(source,listing):
    raw,=(source/'files').glob('evasion_confirm_*')
    meta,summary=read(source/'kernel-metadata.json'),read(raw/'summary.json')
    assert meta['ref']=='masahirotatsuta/defence-ai5' and meta['currentVersionNumber']==6
    assert meta['enableGpu'] is False and meta['enableInternet'] is False
    assert meta['kernelDataSources']==['masahirotatsuta/defence-ai4']
    assert summary['status']=='evasion_complete_pending_recovery' and len(summary['matches'])==84
    assert summary['error_matches']==0 and summary['active_match'] is None
    assert summary['planned_matches']==84 and summary['elapsed_seconds']<8*3600
    assert len(summary['network_check']['probes'])==2 and all(p['reachable'] is False for p in summary['network_check']['probes'])
    baseline=json.loads(subprocess.check_output(['git','show',BASELINE+':kaggle_nb/notebooks/evasion_confirmation.ipynb'],cwd=ROOT))
    assert codes(read(source/'defence-ai5.ipynb'))==codes(baseline)
    assignments={}
    for node in ast.parse(''.join(baseline['cells'][1]['source'])).body:
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id in ('SPEC','HELPER_FILES','DIAG_SPEC','DIAG_FILES'):
                    assignments[target.id]=ast.literal_eval(node.value)
    spec,diagnostic=assignments['SPEC'],assignments['DIAG_SPEC']
    assert read(raw/'diagnostic_spec.json')==diagnostic==summary['diagnostic']==read(HERE/'manifest.json')
    for name,data in dict(assignments['HELPER_FILES'],**assignments['DIAG_FILES']).items():
        assert (raw/'helpers'/name).read_bytes()==data.encode(),name
    for name,h in diagnostic['helper_sha256'].items():assert sha(raw/'helpers'/name)==h,name
    for name,h in spec['base_files'].items():assert sha(raw/'payload'/name)==h,name
    for name,h in spec['agent_files'].items():assert sha(raw/'payload/eval/SubmissionAgent'/name)==h,name
    zip_path=raw/spec['zip_name'];assert sha(zip_path)==spec['zip_sha256']==summary['zip_sha256']
    assert sha(ROOT/'submissions'/spec['zip_name'])==sha(Path('/Users/masahiro/Desktop')/spec['zip_name'])==spec['zip_sha256']
    with zipfile.ZipFile(zip_path) as z:
        assert set(z.namelist())==set(spec['agent_files'])
        for name in z.namelist():assert z.read(name)==(raw/'payload/eval/SubmissionAgent'/name).read_bytes()
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3'
    assert read(raw/'bundle_manifest.json')==read(prep/'submission_runtime_bundle/bundle_manifest.json')
    assert read(raw/'environment.json')==read(prep/'environment.json')
    assert (raw/'installed_packages.txt').read_bytes()==(prep/'installed_packages.txt').read_bytes()
    assert [[r['phase'],r['seed'],r['color'],r['variant']] for r in summary['matches']]==diagnostic['schedule']
    assert diagnostic['seeds']==list(range(26092601,26092621))
    old_seeds={read(p)['seed'] for p in (ROOT/'experiments').rglob('rng_initial.json') if HERE not in p.parents}
    assert not old_seeds.intersection(diagnostic['seeds'])
    rows=[]
    for i,row in enumerate(summary['matches'],1):
        dest=raw/row['directory'];checked=check_result(dest,row['color'])
        assert row['opponent']=='H4' and row['elapsed_seconds']<600
        checked.update(check_outputs(dest,row));assert all(row[k]==v for k,v in checked.items())
        for filename in ('coordinate_ids.json','decision_coordinate_ids.json'):
            mapping=read(dest/filename)['coordinates'];assert len({x['label'] for x in mapping})==len(mapping)
        if row['phase']=='anchor':
            assert check_anchor(dest,diagnostic['baseline'][f"{row['variant']}_{row['color']}"])
            old=ARCHIVE/f"matches/{row['variant']}_{row['seed']}_{row['color']}_0"
            for name in ('trace.jsonl.gz','decisions.jsonl.gz'):
                with gzip.open(dest/name,'rb') as a,gzip.open(old/name,'rb') as b:assert a.read()==b.read()
            assert read(dest/'initial_config.json')==read(old/'initial_config.json')
            assert (dest/'rng_initial.json').read_bytes()==(old/'rng_initial.json').read_bytes()
        rows.append(dict(phase=row['phase'],seed=row['seed'],variant=row['variant'],directory=row['directory'],**checked))
        if i%20==0:print('原本照合:',i,'/84',flush=True)
    assert summary['anchor_checks']==[True]*4 and len(summary['paired_checks'])==40
    assert {(p['seed'],p['color']) for p in summary['paired_checks']}=={(s,c) for s in diagnostic['seeds'] for c in ('Red','Blue')}
    for pair in summary['paired_checks']:
        assert pair['matched'] is True
        assert check_pair(*[raw/f"matches/evaluation_{v}_{pair['seed']}_{pair['color']}" for v in ('A','C')])
    original_analysis=read(raw/'analysis.json');assert analyze(summary,diagnostic)==original_analysis
    statistics=independent_statistics(rows,original_analysis)
    originals=[p for p in raw.rglob('*') if p.is_file()]
    expected={f['fileName'] for f in read(listing)['files'] if f['fileName'].startswith(raw.name+'/') and '/__pycache__/' not in f['fileName']}
    assert {raw.name+'/'+str(p.relative_to(raw)) for p in originals}==expected
    extras=['defence-ai5.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt']
    for p in originals+[source/n for n in extras]:
        if p.suffix not in ('.gz','.pth','.zip'):assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes()),p.name
    analysis=dict(run=raw.name,kaggle_version=6,original_status=summary['status'],recovery_verified=True,
        completed_matches=84,evaluation_matches=80,anchor_matches=4,error_matches=0,matched_initial_pairs=40,
        elapsed_seconds=summary['elapsed_seconds'],maximum_team_action_seconds=max(r['max_team_action_seconds'] for r in rows),
        maximum_rss_bytes=max(r['peak_rss_bytes'] for r in rows),
        physical_steps=sum(r['trace']['steps'] for r in rows),policy_calls=sum(r['decision']['policy_calls'] for r in rows),
        statistics=statistics,matches=rows,
        note='本比較は各40戦、20seed単位でSE。再現4戦と旧探索/160戦を除外。現行A/固定ZIPを維持、回避上書き一律OFFは不採用。')
    out=HERE/'recovered'/raw.name;out.mkdir(parents=True,exist_ok=True);archived=[]
    for p in originals+[source/n for n in extras]:
        if p==zip_path:continue
        dest=out/p.relative_to(raw) if p in originals else out/p.name
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():assert sha(dest)==sha(p),str(dest)
        else:shutil.copy2(p,dest)
        archived.append(dest)
    record=dict(retrieved_on='2026-09-27',kernel=meta['ref'],kaggle_version=6,baseline_commit=BASELINE,
        original_output_files=len(originals),archived_output_files=len(originals)-1,extra_files=len(extras),
        zip_reference='submissions/'+spec['zip_name'],zip_sha256=spec['zip_sha256'],
        checks=['CPU/Internet Off metadata; actual Notebook AST; all helper/base/Agent/H4/weight/ZIP hashes matched',
            'environment manifest/freeze matched prepared runtime; known conflicts unchanged',
            'all 84 result/error/time/RSS/CPU/seed/trace/decision checks passed; four anchor decompressed physical/decision logs byte-identical to version 5',
            '40 A/C pairs have identical initial state and RNG; configuration differs only by evasion override',
            '80 original results independently regrouped into 20 seed units; arithmetic mean/SE/decision and losses matched original analysis',
            'all API-listed non-bytecode outputs archived, duplicate ZIP referenced; signed URLs remain in /tmp'],
        sha256={str(p.relative_to(out)):sha(p) for p in sorted(archived)})
    save(out/'recovery_analysis.json',analysis);save(out/'recovery.json',record)
    print(json.dumps({k:v for k,v in analysis.items() if k not in ('matches','statistics')},ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in statistics.items() if k!='paired_details'},ensure_ascii=False,indent=2))
    print('archived originals:',len(archived))


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
