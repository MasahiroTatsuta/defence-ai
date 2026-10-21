"""fetch_kernel形式の全回収原票を照合。自己申告verifiedだけでは解除しない。"""
import ast
import gzip
import hashlib
import json
from pathlib import Path
import sys
from shared import HERE,ROOT,read,sha,save
sys.path.insert(0,str(HERE/'runtime'))
from cold_gate import verify as cold_check


def inventory(root,name,excluded):
    root=Path(root); entries=read(root/name)
    actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and str(p.relative_to(root)) not in excluded}
    if actual!=set(entries): raise ValueError('raw missing/extra files')
    for n,pin in entries.items():
        p=(root/n).resolve()
        if not p.is_relative_to(root.resolve()) or sha(p)!=pin['sha256'] or p.stat().st_size!=pin['bytes']:
            raise ValueError('raw inventory mismatch: '+n)
    return entries


def code(nb):
    cells=[ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']
    if len(cells)!=4: raise ValueError('four cells required')
    return cells


def verify(archive,number):
    archive=Path(archive); spec=read(archive.parent.parent/'spec.json'); job=spec['jobs'][0]
    if job['job']!=number or job['phase'] not in ('primary','extra'):raise ValueError('performance job differs')
    if spec['release']!=read(archive.parent.parent/'release.json'):raise ValueError('release receipt differs')
    outer=inventory(archive,'inventory.json',{'inventory.json'})
    listed={'files/'+(r.get('fileName') or r['fileNameNullable']) for r in read(archive/'output-list.json')}
    if listed!={n for n in outer if n.startswith('files/')}: raise ValueError('API pagination/coverage differs')
    meta,status=read(archive/'metadata.json'),read(archive/'status.json')
    if (status['status']!='complete' or meta['currentVersionNumber']!=1 or meta['isPrivate'] is not True
        or meta['enableGpu'] is not False or meta['enableTpu'] is not False or meta['enableInternet'] is not False
        or meta['dockerImage']!=spec['docker_image'] or set(meta['kernelDataSources'])!=set(spec['kernel_inputs'])
        or meta['datasetDataSources']!=[spec['dataset_input']]): raise ValueError('saved CPU/offline/image/Input metadata differs')
    if code(read(archive/'notebook.ipynb'))!=code(read(ROOT/job['notebook'])): raise ValueError('saved code differs')
    roots=list((archive/'files').glob(job['run_prefix']+'*'))
    if len(roots)!=1: raise ValueError('ambiguous CPU run root')
    root=roots[0]
    if any(not n.startswith('files/'+root.name+'/') for n in listed): raise ValueError('output outside bound root')
    inventory(root,'evidence_inventory.json',{'evidence_inventory.json','completion.json'})
    if (read(root/'completion.json')['inventory_sha256']!=sha(root/'evidence_inventory.json')
        or read(root/'summary.json')['status']!='native_complete_pending_api_recovery'
        or read(root/'campaign.json')!=spec or read(root/'job.json')!=job
        or read(root/'environment.json')!=spec['bundle_environment']): raise ValueError('native completion/environment differs')
    if (read(root/'first_recovery_gate.json')!=spec['first_recovery_gate']
        or read(root/'recovery_gates.json')!=spec['release']['recovery_gates'] or read(root/'release.json')!=spec['release']):raise ValueError('first recovery gate differs')
    for n,pin in spec['helpers_sha256'].items():
        if sha(root/'helpers'/n)!=pin: raise ValueError('native helper differs')
    if sum(p.stat().st_size for p in root.rglob('*') if p.is_file())>job['output_lease_bytes']:
        raise ValueError('first job output lease exceeded')
    if any(root.rglob('*.zip')):raise ValueError('duplicate ZIP created in output')
    reference=read(root/'c0_reference.json');gate=spec['first_recovery_gate']
    first=ROOT/'experiments/2026-10-20_reward-r1-cpu-first/job01/recovered/files'
    first_root,=first.glob('r1_cpu_smoke_001_*')
    relative='submission/'+spec['l50_zip_name']
    expected=dict(status='reference_verified',kernel_ref=gate['kernel_ref'],version=1,
        evidence_inventory_sha256=gate['evidence_inventory_sha256'],completion_sha256=gate['completion_sha256'],
        source_root_name=first_root.name,source_relative_path=relative,zip_sha256=sha(first_root/relative),
        zip_bytes=(first_root/relative).stat().st_size,members_sha256=spec['l50_files'],zip_created_in_output=False)
    if reference!=expected or expected['zip_sha256']!=spec['l50_zip_sha256']:
        raise ValueError('C0 reference differs from retained original')
    inner=root/'run'; inventory(inner,'inventory.json',{'inventory.json'})
    if (read(inner/'summary.json')['completed_blocks']!=[g[0]['block_id'] for g in job['blocks']]
        or read(inner/'summary.json')['status']!='complete_pending_api_recovery'):
        raise ValueError('native completed blocks differ')
    timing=[]
    for block_index,group in enumerate(job['blocks'],1):
        timing.extend(verify_group(inner,group,spec,block_index))
    return dict(status='api_and_all_files_verified',job_id=job['id'],binding_sha256=spec['cpu_binding']['binding_sha256'],
        verified_matches=sum(map(len,job['blocks'])),performance_samples_added=sum(map(len,job['blocks'])),archive_inventory_sha256=sha(archive/'inventory.json'),
        kernel_ref=meta['ref'],version=1,timing=timing,c0_reference_verified=True,no_duplicate_zip=True,performance_released=spec['performance_released'],first_pair_verified=True)


def verify_group(inner,cards,spec,block_index):
    receipt=read(inner/f'block_{block_index:03d}.json')
    if (receipt['status']!='passed' or receipt['cards']!=cards or receipt['same_cpu'] is not True
        or receipt['initial_state_rng_equal'] is not True or receipt['verification_python'][:2]!=[3,10]):
        raise ValueError('native pair receipt differs')
    for n,pin in receipt['evidence_sha256'].items():
        if sha(inner/'matches'/n)!=pin: raise ValueError('native block evidence differs')
    sys.path.insert(0,str(HERE/'runtime'))
    from check_result import check_result
    meta_rows=[]; reset=[]; trace=[]; timing=[]
    for card in cards:
        dest=inner/'matches'/card['card_id']; m=read(dest/'metrics.json')
        if m['card']!=card or not m['completed'] or m['failure'] is not None or m['pending_deploy_records']!=0:
            raise ValueError('failed/incomplete match')
        check_result(dest,card); timing.append(cold_check(m)); meta_rows.append(m)
        if read(dest/'timing_gate.json')!=timing[-1]: raise ValueError('native timing receipt differs')
        expected={'PoolFocal':spec['cpu_binding']['packages'][card['variant']]['members'],
            'PoolOpponent':spec['cpu_binding']['packages'][card['opponent'] if card['opponent'] in ('C0','A25','B26') else 'C0']['members']}
        if m['projection_sha256']!=expected: raise ValueError('weights/model projection differs')
        if m['live_nr1'] or m['model_warmup'] or m['torch_threads']!=1: raise ValueError('policy intervention/warmup/thread drift')
        for stream in m['streams']:
            h=hashlib.sha256(); count=size=0
            with gzip.open(dest/stream['file'],'rb') as f:
                for line in f: h.update(line); count+=1; size+=len(line)
            if (h.hexdigest(),count,size)!=(stream['sha256'],stream['rows'],stream['bytes']): raise ValueError('truncated stream')
        with gzip.open(dest/'common.jsonl.gz','rt') as f:
            found=[json.loads(s)['rng'] for s in f if '"reset_rng"' in s]
        if len(found)!=1: raise ValueError('fresh reset count differs')
        reset.append(found[0]); t=read(dest/'trace_manifest.json'); trace.append((t['initial_state_sha256'],t['config_sha256']))
    fields=('python_version','python_executable','cpu_identity','cpu_affinity','worker_session','torch_config',
            'torch_threads','torch_interop_threads','deterministic_algorithms','initial_rng')
    if any(any(m[k]!=meta_rows[0][k] for k in fields) for m in meta_rows[1:]) or len(set(trace))!=1 or any(v!=reset[0] for v in reset):
        raise ValueError('same CPU/mission/initial physical/RNG mismatch')
    return timing


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--job',type=int,choices=[2,3,4,5],required=True);a=p.parse_args()
    if a.out.exists():raise FileExistsError('fresh audit output required')
    save(a.out,verify(a.archive,a.job))
