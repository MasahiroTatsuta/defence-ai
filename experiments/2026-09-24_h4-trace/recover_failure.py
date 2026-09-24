"""defence-ai5保存版3の原本を照合。旧判定は保持し、CRS参照差を独立解析。"""
import ast
from collections import Counter
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from trace_io import ReferenceNormalizer, encoded

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'experiments/2026-09-18_cpu-checkpoint'))
from check_result import check_result
BASELINE='5037a61'


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def codes(nb):return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']


def differences(a,b,path=()):
    if type(a)!=type(b):yield path
    elif isinstance(a,dict):
        for k in sorted(a.keys()|b.keys()):
            if k not in a or k not in b:yield path+(k,)
            else:yield from differences(a[k],b[k],path+(k,))
    elif isinstance(a,list):
        if len(a)!=len(b):yield path+('length',)
        else:
            for i,(x,y) in enumerate(zip(a,b)):yield from differences(x,y,path+(str(i),))
    elif a!=b:yield path


def compare_raw_traces(pair):
    normalizers=[ReferenceNormalizer(),ReferenceNormalizer()]
    digests=[hashlib.sha256(),hashlib.sha256()]
    raw_hashes=[hashlib.sha256(),hashlib.sha256()]
    sizes=[0,0];initial=[];counts=Counter();frames=0
    with gzip.open(pair[0]/'trace.jsonl.gz','rb') as fa,gzip.open(pair[1]/'trace.jsonl.gz','rb') as fb:
        for i,lines in enumerate(itertools.zip_longest(fa,fb)):
            assert all(line is not None for line in lines),'frame count mismatch'
            values=[json.loads(line) for line in lines]
            for p in differences(*values):
                assert len(p)>2 and p[-2]=='crs' and p[-1] in ('m','e'),p
                counts['/'.join(p[-3:])]+=1
            canonical=[encoded(n.normalize(v))+b'\n' for n,v in zip(normalizers,values)]
            assert canonical[0]==canonical[1],i
            for j in range(2):
                raw_hashes[j].update(lines[j]);sizes[j]+=len(lines[j]);digests[j].update(canonical[j])
                if i==0:initial.append(hashlib.sha256(encoded(normalizers[j].normalize(values[j]['state']))).hexdigest())
            frames+=1
    for i,p in enumerate(pair):
        m=read(p/'trace_manifest.json')
        assert m['completed'] and m['frames']==frames and m['steps']==frames-1
        assert raw_hashes[i].hexdigest()==m['trace_sha256'] and sizes[i]==m['uncompressed_bytes']
    assert len(set(initial))==1 and digests[0].hexdigest()==digests[1].hexdigest()
    return dict(frames_per_match=frames,steps_per_match=frames-1,raw_reference_differences=sum(counts.values()),
        difference_paths=dict(counts),normalized_trace_sha256=digests[0].hexdigest(),
        normalized_initial_sha256=initial[0],crs_identity_counts=[len(n.coordinates) for n in normalizers],
        all_non_reference_values_exactly_equal=True,normalizer_source_sha256=sha(HERE/'trace_io.py'))


def main(source,listing):
    raw,=(source/'files').glob('h4_trace_*')
    meta,summary=read(source/'kernel-metadata.json'),read(raw/'summary.json')
    assert meta['ref']=='masahirotatsuta/defence-ai5' and meta['currentVersionNumber']==3
    assert meta['enableGpu'] is False and meta['enableInternet'] is False
    assert meta['kernelDataSources']==['masahirotatsuta/defence-ai4']
    assert summary['status']=='reproducibility_failed' and len(summary['matches'])==2
    assert summary['error_matches']==0 and summary['active_match'] is None
    assert summary['reproducibility'][0]['differences']==['trace_sha256','initial_state_sha256']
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
    assert read(raw/'diagnostic_spec.json')==assignments['DIAG_SPEC']
    for name,h in spec['base_files'].items():assert sha(raw/'payload'/name)==h,name
    for name,h in spec['agent_files'].items():assert sha(raw/'payload/eval/SubmissionAgent'/name)==h,name
    zip_path=raw/spec['zip_name'];assert sha(zip_path)==spec['zip_sha256']==sha(ROOT/'submissions'/spec['zip_name'])
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3'
    assert read(raw/'bundle_manifest.json')==read(prep/'submission_runtime_bundle/bundle_manifest.json')
    assert read(raw/'environment.json')==read(prep/'environment.json')
    assert (raw/'installed_packages.txt').read_bytes()==(prep/'installed_packages.txt').read_bytes()
    pair=[]
    for i,row in enumerate(summary['matches']):
        assert row['seed']==24092401 and row['repeat']==i and row['color']=='Red' and row['opponent']=='H4'
        dest=raw/row['directory'];pair.append(dest)
        checked=check_result(dest,'Red');assert all(row[k]==v for k,v in checked.items())
        assert row['trace']==read(dest/'trace_manifest.json')
        assert 0<len(read(dest/'metrics.json')['cpu_affinity'])<=4
    for name in ['initial_config.json','rng_initial.json']:
        assert read(pair[0]/name)==read(pair[1]/name),name
    results=[read(p/'0/validation_results.json') for p in pair]
    for key in ['own','status','win','loss','draw']:assert results[0][key]==results[1][key]
    ds=[next(iter(r['details'].values())) for r in results]
    # 実時間だけを除き全対戦結果を比較。Manager設定も一致する。
    assert {k:v for k,v in ds[0].items() if k!='finishedTime'}=={k:v for k,v in ds[1].items() if k!='finishedTime'}
    trace_analysis=compare_raw_traces(pair)
    originals=[p for p in raw.rglob('*') if p.is_file()]
    expected={f['fileName'] for f in read(listing)['files'] if '/__pycache__/' not in f['fileName']}
    assert {raw.name+'/'+str(p.relative_to(raw)) for p in originals}==expected
    extras=['defence-ai5.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt']
    for p in originals+[source/n for n in extras]:
        if p.suffix not in ['.gz','.pth','.zip']:
            assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes()),p.name
    out=HERE/'recovered'/raw.name;out.mkdir(parents=True)
    for p in originals:
        if p==zip_path:continue
        dest=out/p.relative_to(raw);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    for n in extras:shutil.copy2(source/n,out/n)
    analysis=dict(run=raw.name,kaggle_version=3,original_status=summary['status'],
        cause='Trace comparison included per-process CRS manager/entity UUIDs; no numeric/action/result divergence.',
        completed_matches=2,planned_matches=8,error_matches=0,elapsed_seconds=summary['elapsed_seconds'],
        score_each=summary['matches'][0]['score'],outcome_each=summary['matches'][0]['outcome'],
        maximum_team_action_seconds=max(r['max_team_action_seconds'] for r in summary['matches']),
        maximum_rss_bytes=max(r['peak_rss_bytes'] for r in summary['matches']),trace_analysis=trace_analysis,
        note='原本を成功へ書き換えない。既存ペアの正規化一致を確認、残り6戦と修正版Kaggle実行は未確認。')
    record=dict(retrieved_on='2026-09-25',kernel=meta['ref'],kaggle_version=3,baseline_commit=BASELINE,
        original_output_files=len(originals),archived_output_files=len(originals)-1,extra_files=len(extras),
        zip_reference='submissions/'+spec['zip_name'],zip_sha256=spec['zip_sha256'],analysis=analysis,
        checks=['CPU/Internet Off metadata, original Notebook AST, all sources/weights/helpers/ZIP verified',
                'all API-listed outputs except bytecode recovered; signed URLs remain in /tmp',
                'both successful match results, time/RSS and seed/initial config verified',
                'raw gzip traces decoded and hashes/bytes checked; every differing leaf is CRS m/e',
                'persistent bijective CRS reference normalization preserves identity changes and exact numeric/action data'],
        sha256={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()})
    for name,data in [('analysis.json',analysis),('recovery.json',record)]:
        (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(analysis,ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
