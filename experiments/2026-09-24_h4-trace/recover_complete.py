"""保存版4を原本/ソース/全traceから独立照合。標準ライブラリのみ。"""
import ast
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

from recover_failure import read, sha, codes, check_result
from compare_trace import compare
from trace_io import encoded

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASELINE='ea553cc'


def check_trace(dest):
    manifest=read(dest/'trace_manifest.json')
    assert manifest['completed'] and manifest['canonicalization_version']==2
    digest=hashlib.sha256();size=0;frames=0;previous=None
    with gzip.open(dest/'trace.jsonl.gz','rb') as stream:
        for i,line in enumerate(stream):
            digest.update(line);size+=len(line);frame=json.loads(line)
            assert encoded(frame)+b'\n'==line
            state=frame['state'];assert len(state['fighters'])==10
            if i==0:
                assert frame['kind']=='reset' and state['time']==0
                assert hashlib.sha256(encoded(state)).hexdigest()==manifest['initial_state_sha256']
            else:
                assert frame['kind']=='step' and frame['index']==i
                assert frame['action_time']==previous and state['time']>previous
            previous=state['time'];frames+=1
    assert frames==manifest['frames']==manifest['steps']+1
    assert size==manifest['uncompressed_bytes'] and size<=128*1024**2
    assert digest.hexdigest()==manifest['trace_sha256']
    config=read(dest/'initial_config.json')
    assert hashlib.sha256(encoded({k:config[k] for k in ('manager','factory')})).hexdigest()==manifest['config_sha256']
    mapping=read(dest/'coordinate_ids.json')
    assert len(set(x['label'] for x in mapping['coordinates']))==len(mapping['coordinates'])
    result=next(iter(read(dest/'0/validation_results.json')['details'].values()))
    assert result['step_count']==manifest['steps'] and result['spentTime']==previous
    return dict(frames=frames,steps=frames-1,trace_sha256=digest.hexdigest(),simulation_seconds=previous)


def main(source,listing):
    raw,=(source/'files').glob('h4_trace_*')
    meta,summary=read(source/'kernel-metadata.json'),read(raw/'summary.json')
    assert meta['ref']=='masahirotatsuta/defence-ai5' and meta['currentVersionNumber']==4
    assert meta['enableGpu'] is False and meta['enableInternet'] is False
    assert meta['kernelDataSources']==['masahirotatsuta/defence-ai4']
    assert summary['status']=='trace_complete_pending_recovery' and len(summary['matches'])==8
    assert summary['error_matches']==0 and summary['active_match'] is None
    baseline=json.loads(subprocess.check_output(['git','show',BASELINE+':kaggle_nb/notebooks/h4_guard_diagnostics.ipynb'],cwd=ROOT))
    assert codes(read(source/'defence-ai5.ipynb'))==codes(baseline)
    assignments={}
    for node in ast.parse(''.join(baseline['cells'][1]['source'])).body:
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id in ['SPEC','HELPER_FILES','DIAG_SPEC','DIAG_FILES']:
                    assignments[target.id]=ast.literal_eval(node.value)
    spec=assignments['SPEC']
    for name,data in dict(assignments['HELPER_FILES'],**assignments['DIAG_FILES']).items():
        assert (raw/'helpers'/name).read_bytes()==data.encode(),name
    assert read(raw/'diagnostic_spec.json')==assignments['DIAG_SPEC']==summary['diagnostic']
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
    expected_grid={(s,c,r) for s in (24092401,24092402) for c in ('Red','Blue') for r in (0,1)}
    assert {(m['seed'],m['color'],m['repeat']) for m in summary['matches']}==expected_grid
    rows=[]
    for row in summary['matches']:
        dest=raw/row['directory'];checked=check_result(dest,row['color'])
        assert all(row[k]==v for k,v in checked.items()) and row['opponent']=='H4'
        assert row['trace']==read(dest/'trace_manifest.json')
        assert 0<len(read(dest/'metrics.json')['cpu_affinity'])<=4
        rng=read(dest/'rng_initial.json')
        assert rng['seed']==row['seed'] and rng['pythonhashseed']==str(row['seed']) and rng['deterministic_algorithms'] is True
        rows.append(dict(seed=row['seed'],repeat=row['repeat'],directory=row['directory'],**checked,**check_trace(dest)))
    assert len(summary['reproducibility'])==4
    for pair in summary['reproducibility']:
        a,b=raw/pair['first'],raw/pair['second'];comparison=compare(a,b)
        assert pair['matched'] is True and pair['differences']==comparison['differences']==[]
        # 比較器のhashだけでなく、展開した原本bytes/全結果も独立照合。
        with gzip.open(a/'trace.jsonl.gz','rb') as x,gzip.open(b/'trace.jsonl.gz','rb') as y:
            assert x.read()==y.read()
        for name in ('initial_config.json','rng_initial.json'):assert read(a/name)==read(b/name)
        details=[next(iter(read(p/'0/validation_results.json')['details'].values())) for p in (a,b)]
        assert [{k:v for k,v in d.items() if k!='finishedTime'} for d in details][0]=={k:v for k,v in details[1].items() if k!='finishedTime'}
    originals=[p for p in raw.rglob('*') if p.is_file()]
    expected={f['fileName'] for f in read(listing)['files'] if f['fileName'].startswith(raw.name+'/') and '/__pycache__/' not in f['fileName']}
    assert {raw.name+'/'+str(p.relative_to(raw)) for p in originals}==expected
    extras=['defence-ai5.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt']
    for p in originals+[source/n for n in extras]:
        if p.suffix not in ['.gz','.pth','.zip']:
            assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes()),p.name
    unique=[r for r in rows if r['repeat']==0]
    analysis=dict(run=raw.name,kaggle_version=4,original_status=summary['status'],recovery_verified=True,
        completed_matches=8,error_matches=0,matched_pairs=4,elapsed_seconds=summary['elapsed_seconds'],
        outcomes_all=dict(Counter(r['outcome'] for r in rows)),unique_conditions=4,
        outcomes_unique=dict(Counter(r['outcome'] for r in unique)),descriptive_unique_mean=sum(r['score'] for r in unique)/4,
        maximum_team_action_seconds=max(r['max_team_action_seconds'] for r in rows),
        maximum_rss_bytes=max(r['peak_rss_bytes'] for r in rows),matches=rows,
        note='4条件を各2回反復。8独立標本としてSE/採否を計算しない。方策/重み/ZIPを維持。')
    out=HERE/'recovered'/raw.name;out.mkdir(parents=True)
    for p in originals:
        if p==zip_path:continue
        dest=out/p.relative_to(raw);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    for n in extras:shutil.copy2(source/n,out/n)
    record=dict(retrieved_on='2026-09-25',kernel=meta['ref'],kaggle_version=4,baseline_commit=BASELINE,
        original_output_files=len(originals),archived_output_files=len(originals)-1,extra_files=len(extras),
        zip_reference='submissions/'+spec['zip_name'],zip_sha256=spec['zip_sha256'],
        checks=['CPU/Internet Off metadata, executed Notebook AST and all sources/weights/helpers/ZIP verified',
                'environment manifest/freeze exactly equal to prepared runtime; known conflicts unchanged',
                '8 result/error/time/RSS/CPU/seed/step checks independently passed',
                'all gzip frames decoded and hashes/bytes/initial config checked; four pairs decompressed byte-identical',
                'all API-listed outputs except bytecode recovered; signed URLs remain in /tmp'],
        sha256={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()})
    for name,data in [('analysis.json',analysis),('recovery.json',record)]:
        (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in analysis.items() if k!='matches'},ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
