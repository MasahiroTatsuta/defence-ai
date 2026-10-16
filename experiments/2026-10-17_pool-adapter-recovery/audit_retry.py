"""再実行4戦を回収後、stdlibだけで全原本・最新API・厳密一致を独立再検査。"""
import ast
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import gzip
import hashlib
from itertools import zip_longest
import json
import math
from pathlib import Path
import re
import sys
import urllib.parse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT / 'experiments/2026-10-17_pool-runtime-retry1'
sys.path.insert(0, str(ROOT / 'kaggle_nb'))
from fetch_kernel import API, fetch_files, get, token


def read(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def encoded(v): return json.dumps(v, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()
def rows(p):
    with gzip.open(p, 'rt') as f:
        for line in f: yield json.loads(line)


def normalizer_class():
    nb = read(ROOT / 'kaggle_nb/notebooks/nr1_behavior_phase2_j01.ipynb')
    tree = ast.parse(nb['cells'][0]['source'])
    helpers = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == 'HELPER_FILES' for t in n.targets))
    cls = next(n for n in ast.parse(helpers['trace_io.py']).body if isinstance(n, ast.ClassDef) and n.name == 'ReferenceNormalizer')
    scope = dict(re=re, native=lambda value: value)
    exec(compile(ast.Module(body=[cls], type_ignores=[]), 'pinned ReferenceNormalizer AST', 'exec'), scope)
    return scope['ReferenceNormalizer']


def compare(a, b, name):
    klass = normalizer_class()
    na, nb = klass(), klass()
    na.ids, nb.ids = read(a/'track_ids_final.json'), read(b/'track_ids_final.json')
    count = 0
    for x, y in zip_longest(rows(a/name), rows(b/name)):
        assert x is not None and y is not None, name
        assert encoded(na.normalize(x)) == encoded(nb.normalize(y)), (name, count)
        count += 1
    return count


def check_stream(path, item):
    h = hashlib.sha256(); count = size = 0
    with gzip.open(path, 'rb') as f:
        for line in f:
            h.update(line); count += 1; size += len(line)
    assert [h.hexdigest(), count, size] == [item['sha256'], item['rows'], item['bytes']]


def match(path, card, c0):
    m = read(path/'metrics.json')
    result = read(path/'0/validation_results.json')
    d, = result['details'].values()
    assert m['card'] == read(path/'card.json') == card and m['completed'] and m['failure'] is None
    assert m['includes_first_model_load'] and not m['model_warmup'] and not m['live_nr1']
    assert m['projection_sha256'] == {'PoolFocal': c0, 'PoolOpponent': c0}
    assert m['adapter_opponent'] == (card['variant'] == 'frozen_adapter_opponent')
    assert m['python_version'][:2] == [3, 10] and m['torch_threads'] == 1
    assert m['pending_deploy_records'] == 0 and 0 < m['peak_rss_bytes'] < 7.5*1024**3
    assert result['status'] == 'success' and sum(result[k] for k in ('win','loss','draw')) == 1
    assert not any(d.get(k) for k in ('error','red_error_message','blue_error_message'))
    assert 1 <= len(m['cpu_affinity']) <= 4
    for color in ('Red','Blue'):
        for field in ('team_action_seconds','conservative_team_seconds'):
            assert m[field][color] and all(math.isfinite(x) and 0 <= x < 3 for x in m[field][color])
        assert len(m['team_action_seconds'][color]) == len(m['conservative_team_seconds'][color])
    diag = d['diagnostics']
    assert diag['distribution_version'] == '1.1.0' and diag['schema'] == 'v1.1.0-hit-events-v1'
    assert abs(sum(map(Decimal, map(str, d['scores'].values()))) - 1) < Decimal('2e-15')
    if result['draw']: assert d['scores'] == {'Red':.5,'Blue':.5}
    else:
        winner = card['color'] if result['win'] else ('Blue' if card['color']=='Red' else 'Red')
        hits, shots = diag['hit_counts'][winner], diag['launched_missiles'][winner]
        assert type(hits) is int and type(shots) is int and 0 <= hits <= shots
        rate = Decimal(hits)/Decimal(shots) if shots else Decimal(0)
        bonus = Decimal('.1')*max(Decimal(0),min(Decimal(1),Decimal(2)-Decimal(str(diag['spent_time']))/900))
        assert abs(Decimal(str(d['scores'][winner]))-(Decimal('.6')+Decimal('.3')*rate+bonus)) < Decimal('2e-15')
    for item in m['streams']: check_stream(path/item['file'], item)
    tm, truth = read(path/'trace_manifest.json'), read(path/'truth_manifest.json')
    assert tm['completed'] and truth['completed'] and tm['frames'] == tm['steps']+1
    check_stream(path/'trace.jsonl.gz', dict(sha256=tm['trace_sha256'], rows=tm['frames'], bytes=tm['uncompressed_bytes']))
    check_stream(path/'truth_events.jsonl.gz', truth['events'])
    calls = [r for r in rows(path/'common.jsonl.gz') if r['kind']=='policy' and not r['done']]
    assert calls and all(r['policy_kind']=='L50' and r['forward']['valid'] and r['forward']['hidden_elements']==512
                         and sum(r['forward']['counts'].values())==37 for r in calls)
    for color in ('Red','Blue'):
        assert sum(r['cold_model'] for r in calls if r['agent'].startswith(color)) == 1
    assert not list(rows(path/'decisions.jsonl.gz'))
    return dict(card=card, scores=d['scores'], end_reason=d['endReason'], policy_calls=len(calls),
                max_conservative_seconds=max(x for values in m['conservative_team_seconds'].values() for x in values),
                max_action_seconds=max(x for values in m['team_action_seconds'].values() for x in values),
                peak_rss_bytes=m['peak_rss_bytes'], trace_frames=tm['frames'], truth_events=truth['events']['rows'])


def main():
    global RUN
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir',type=Path,default=RUN)
    args=parser.parse_args()
    RUN=args.run_dir.resolve()
    assert RUN.parent==ROOT/'experiments' and RUN.name in ('2026-10-17_pool-runtime-retry1','2026-10-17_pool-runtime-retry2')
    label=RUN.name.rsplit('-',1)[1]
    spec = read(RUN/'campaign.json'); credential = token(); results=[]; total_files=total_bytes=0; clocks=[]
    for job in spec['jobs']:
        dest = RUN/f"job{job['job']:02d}"; archive=dest/'recovered'; inventory=read(archive/'inventory.json')
        allfiles={str(p.relative_to(archive)):p for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'}
        assert set(allfiles)==set(inventory)
        for name,p in allfiles.items(): assert sha(p)==inventory[name]['sha256'] and p.stat().st_size==inventory[name]['bytes']
        total_files += len(allfiles)+1; total_bytes += sum(p.stat().st_size for p in archive.rglob('*') if p.is_file())
        execution=read(dest/'execution.json'); q=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=execution['slug']))
        pull=get(API+'/kernels/pull?'+q,credential); status=get(API+'/kernels/status?'+q,credential)
        files,log=fetch_files('masahirotatsuta',execution['slug'],credential); meta=pull['metadata']
        assert status['status']=='complete' and meta['currentVersionNumber']==1 and meta['isPrivate']
        assert all(meta[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
        assert meta['dockerImage']==spec['docker_image'] and meta['id']==read(dest/'response.json')['kernelId']
        assert set(meta['kernelDataSources'])==set(execution['kernel_inputs']) and meta['datasetDataSources']==[spec['dataset_input']]
        local=read(ROOT/job['notebook']); saved=json.loads(pull['blob']['source'])
        assert saved['metadata']['kernelspec']==local['metadata']['kernelspec']
        for actual in (saved,read(archive/'notebook.ipynb')):
            assert len(actual['cells'])==4
            assert [ast.dump(ast.parse(''.join(c['source']))) for c in actual['cells']]==[ast.dump(ast.parse(''.join(c['source']))) for c in local['cells']]
        names={i.get('fileName') or i.get('fileNameNullable') for i in files}
        assert {n for n in names if n.startswith(job['run_prefix'])}=={str(p.relative_to(archive/'files')) for p in (archive/'files').rglob('*') if p.is_file()}
        assert json.loads(log)==read(archive/'kernel-log.json')
        root,=(archive/'files').glob(job['run_prefix']+'*')
        assert read(root/'campaign.json')==spec and read(root/'job.json')==job and read(root/'environment.json')==spec['bundle_environment']
        for name,pin in spec['helpers_sha256'].items(): assert sha(root/'helpers'/name)==pin
        inner=root/'run'; summary=read(inner/'summary.json'); clocks.append(summary['stage_started_utc'])
        assert summary['status']=='complete_pending_api_recovery' and summary['active_match'] is None
        receipt=read(dest/'recovery_report.json'); assert receipt['status']=='api_and_all_files_verified'
        for group in job['blocks']:
            paths=[inner/'matches'/c['card_id'] for c in group]
            checked=[match(p,c,spec['cpu_binding']['c0_members']) for p,c in zip(paths,group)]
            a,b=map(lambda p:read(p/'metrics.json'),paths)
            for k in ('cpu_identity','cpu_affinity','python_executable','torch_config','torch_threads','initial_rng','final_rng','worker_session'):
                assert a[k]==b[k], k
            compared={name:compare(*paths,name) for name in ('common.jsonl.gz','trace.jsonl.gz','truth_events.jsonl.gz')}
            da,db=[next(iter(read(p/'0/validation_results.json')['details'].values())) for p in paths]
            for k in ('scores','endReason','numAlives','step_count','diagnostics','error','red_error_message','blue_error_message'): assert da[k]==db[k]
            results.append(dict(job=job['job'],kernel_ref=meta['ref'],kernel_id=meta['id'],matches=checked,strict_equal_rows=compared))
        (HERE/f"{label}-job{job['job']:02d}-latest-api.json").write_text(json.dumps(dict(metadata=meta,status=status,output_names=sorted(names)),ensure_ascii=False,indent=2)+'\n')
    assert len(set(clocks))==1 and len(results)==2
    report=dict(status='passed',checked_at=datetime.now(timezone.utc).isoformat(),original_files=total_files,
                original_bytes=total_bytes,verified_native_matches=4,errors=0,performance_samples_added=0,
                stage_started_utc=clocks[0],pairs=results,cpp_rng_internal_state_captured=False,
                actual_gpu_generation_verified=False,training_runs=0,model_loads_local=0)
    (HERE/f'{label}_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print('独立検査合格: 4戦/2対、全原本',total_files,'件/',total_bytes,'bytes')


if __name__=='__main__':main()
