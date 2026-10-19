"""D0残6戦の全GET原票・保存4セル・固定環境・中立性を独立照合。"""
import ast
import json
from pathlib import Path
import sys
from build import HERE,ROOT,read,save,sha
from fetch_shared import fetch
from audit_remaining import audit_remaining


def codes(nb):
    if nb.get('metadata',{}).get('kernelspec')!=dict(display_name='Python 3',language='python',name='python3'):
        raise ValueError('kernelspec changed')
    values=[ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']
    if len(values)!=4:raise ValueError('expected exactly four cells')
    return values


def verify_api(archive,job,spec,expected_notebook):
    archive=Path(archive);meta,status=read(archive/'metadata.json'),read(archive/'status.json')
    if status['status']!='complete' or meta['currentVersionNumber']!=1 or not meta['isPrivate']:
        raise ValueError('not completed private v1')
    if meta['dockerImage']!=spec['docker_image'] or any(meta[k] is not False for k in ('enableGpu','enableTpu','enableInternet')):
        raise ValueError('actual CPU/offline/image differs')
    if set(meta['kernelDataSources'])!=set(spec['kernel_inputs']) or meta['datasetDataSources']!=[spec['dataset_input']]:
        raise ValueError('actual Inputs changed')
    if codes(read(archive/'notebook.ipynb'))!=codes(read(expected_notebook)):raise ValueError('actual saved code differs')
    inventory=read(archive/'inventory.json')
    actual={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p!=archive/'inventory.json'}
    if actual!=set(inventory):raise ValueError('recovery file set differs')
    listing=read(archive/'output-list.json')
    if {'files/'+(r.get('fileName') or r['fileNameNullable']) for r in listing}!={n for n in inventory if n.startswith('files/')}:
        raise ValueError('API output list differs')
    for name,pin in inventory.items():
        path=archive/name
        if path.stat().st_size!=pin['bytes'] or sha(path)!=pin['sha256']:raise ValueError('raw download changed: '+name)
    roots=list((archive/'files').glob(job['run_prefix']+'*'))
    if len(roots)!=1:raise ValueError('output run missing/ambiguous')
    root=roots[0]
    if read(root/'summary.json')['status']!='complete_pending_api_recovery' or read(root/'campaign.json')!=spec:
        raise ValueError('native campaign incomplete or changed')
    if read(root/'environment.json')!=spec['bundle_environment']:raise ValueError('native environment differs')
    for name,pin in spec['helpers_sha256'].items():
        if sha(root/'helpers'/name)!=pin:raise ValueError('inherited helper changed')
    for name,pin in spec['probe_files_sha256'].items():
        if sha(root/'probe'/name)!=pin:raise ValueError('actual probe source changed')
    complete=read(root/'completion.json')
    if complete['inventory_sha256']!=sha(root/'evidence_inventory.json') or complete['matches']!=6:
        raise ValueError('native inventory receipt differs')
    internal=read(root/'evidence_inventory.json')
    actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name not in ('evidence_inventory.json','completion.json')}
    if actual!=set(internal):raise ValueError('native output incomplete')
    for name,pin in internal.items():
        if sha(root/name)!=pin['sha256'] or (root/name).stat().st_size!=pin['bytes']:raise ValueError('native output changed')
    if read(root/'first_pair_api_receipt.json')!=spec['first_pair_receipt']:raise ValueError('first API receipt differs')
    first=read(root/'first_pair_native_reaudit.json')
    for key in ('status','role','binding_sha256','raw_inventory_sha256'):
        if first[key]!=spec['first_pair_receipt'][key]:raise ValueError('first native re-audit differs')
    audit=audit_remaining(root/'run',root/'probe')
    audit_path=archive.parent/'independent_audit.json'
    if audit_path.exists():
        if read(audit_path)!=audit:raise ValueError('independent re-audit changed')
    else:save(audit_path,audit)
    audit.update(kaggle_saved_version_metadata_verified=True,kernel_ref=meta['ref'],version=1,
        actual_saved_cells=4,actual_cpu_offline_image_inputs_verified=True,api_inventory_sha256=sha(archive/'inventory.json'))
    save(archive.parent/'saved_version_audit.json',audit)
    return dict(status='api_and_all_files_verified',kernel_ref=meta['ref'],kernel_id=meta['id'],version=1,
        verified_matches=6,run_root=str(root),raw_files=len(inventory),output_bytes=sum(p['bytes'] for p in inventory.values()),
        archive_inventory_sha256=sha(archive/'inventory.json'),observer_neutral=True,performance_samples_added=0,
        diagnostic_verified_full_matches=6,verified_pairs=3,audit_sha256=sha(archive.parent/'saved_version_audit.json'))
