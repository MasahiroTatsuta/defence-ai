"""保存版全出力をGETで回収、JSON/bytes/ASTだけで独立照合。Macで重みをロードしない。"""
import ast
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from io_utils import read,save,sha
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]

def codes(nb):
    if nb.get('metadata',{}).get('kernelspec')!=dict(display_name='Python 3',language='python',name='python3'):raise ValueError('Python kernelspec missing')
    return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']

def fetch(slug,archive):
    sys.path.insert(0,str(ROOT/'kaggle_nb'))
    from fetch_kernel import API,get,token,fetch_files
    credential=token();query=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=slug))
    pulled=get(API+'/kernels/pull?'+query,credential);status=get(API+'/kernels/status?'+query,credential)
    if status['status'] not in ('complete','error','cancelAcknowledged'):raise ValueError('still running')
    files,log=fetch_files('masahirotatsuta',slug,credential);archive=Path(archive);archive.mkdir(parents=True,exist_ok=True)
    texts={'metadata.json':json.dumps(pulled['metadata'],ensure_ascii=False,sort_keys=True,indent=2)+'\n',
        'status.json':json.dumps(status,sort_keys=True,indent=2)+'\n','notebook.ipynb':pulled['blob']['source'],'kernel-log.json':log or '[]',
        'output-list.json':json.dumps([{k:v for k,v in item.items() if 'url' not in k.lower()} for item in files],sort_keys=True,indent=2)+'\n'}
    for name,value in texts.items():
        path=archive/name
        if path.exists() and path.read_text()!=value:raise ValueError('refuse API snapshot overwrite')
        if not path.exists():path.write_text(value)
    for item in files:
        name=item.get('fileName') or item['fileNameNullable']
        if Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('unsafe output path')
        path=archive/'files'/name;path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():continue
        temp=path.with_name(path.name+'.downloading')
        with urllib.request.urlopen(item.get('url') or item['urlNullable'],timeout=120) as response,temp.open('wb') as output:
            for block in iter(lambda:response.read(1024*1024),b''):output.write(block)
        temp.replace(path)
    inventory={str(p.relative_to(archive)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in archive.rglob('*') if p.is_file() and p!=archive/'archive_inventory.json'}
    if (archive/'archive_inventory.json').exists() and read(archive/'archive_inventory.json')!=inventory:raise ValueError('recovery changed')
    save(archive/'archive_inventory.json',inventory)

def verify_inventory(root,filename,exclude_nested=False):
    inv=read(root/filename)
    actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p!=root/filename and (not exclude_nested or p.name!='inventory.json')}
    if set(inv)!=actual:raise ValueError('missing/extra evidence files')
    for name,item in inv.items():
        p=(root/name).resolve()
        if not p.is_relative_to(root.resolve()) or sha(p)!=item['sha256'] or p.stat().st_size!=item['bytes']:raise ValueError('evidence checksum mismatch: '+name)
    return inv

def verify_api(archive,spec,nb):
    archive=Path(archive);inv=verify_inventory(archive,'archive_inventory.json');meta=read(archive/'metadata.json')
    if read(archive/'status.json')['status']!='complete' or meta['currentVersionNumber']!=1 or not meta['isPrivate']:raise ValueError('Notebook incomplete')
    if meta['dockerImage']!=spec['gpu_image'] or meta['machineShape']!='NvidiaTeslaT4' or not meta['enableGpu'] or not meta['enableInternet'] or meta['enableTpu']:raise ValueError('GPU metadata mismatch')
    if set(meta['kernelDataSources'])!=set(spec['kernel_inputs']) or meta['datasetDataSources']!=[spec['dataset']]:raise ValueError('Input refs changed')
    if codes(read(archive/'notebook.ipynb'))!=codes(read(nb)):raise ValueError('actual source changed')
    roots=list((archive/'files').glob('gpu_pool_smoke_*'))
    if len(roots)!=1:raise ValueError('ambiguous run output')
    root=roots[0];verify_inventory(root,'inventory.json',True)
    if read(root/'campaign.json')!=spec or read(root/'summary.json')['status']!='passed_pending_api_recovery':raise ValueError('run campaign/status mismatch')
    binding=read(root/'binding.json')
    if binding!=read(HERE/'binding.json'):raise ValueError('native source binding changed')
    for name,pin in binding['payload_sha256'].items():
        relative=name.removeprefix('repo/handyrl/')
        if name.startswith('repo/handyrl/') and relative in binding['handyrl_original_sha256']:
            if sha(root/name)!=read(root/'patch_manifest.json')[relative]['after']:raise ValueError('patched HandyRL changed')
        elif sha(root/name)!=pin:raise ValueError('payload source changed: '+name)
    env=read(root/'environment.json');result=read(root/'smoke_verification.json')
    if env['status']!='passed' or env['finite_tensors']!=315 or result['status']!='passed' or result['mode']!='smoke' or result['main_started']:raise ValueError('native verification failed')
    if result['matched_initial_scenarios']!=[0,1,2,3] or result['gpu_uuid']!=env['gpu_uuid']:raise ValueError('paired physical scenarios/GPU mismatch')
    updates={}
    for arm in ('A','B'):
        armroot=root/'smoke'/arm;report=read(armroot/'arm_report.json');passed=result['arms'][arm]
        if report['completed_matches']!=4 or report['optimizer_updates']<32 or report['replay']['records']!=16 or report['replay']['untrainable_records']!=0 or not report['normal_shutdown']:raise ValueError('arm incomplete/replay leak')
        if not all(passed[k] for k in ('strict_cpu_load','all_finite','changed','replay_learner_only')):raise ValueError('CPU reload/weight check failed')
        if sha(root/passed['selected_checkpoint'])!=passed['checkpoint_sha256']:raise ValueError('selected model checksum changed')
        episodes=list((armroot/'episodes').glob('*/episode.json'))
        if len(episodes)!=4 or list((armroot/'episodes').glob('*/failure.json')):raise ValueError('episode failure/missing')
        for episode in episodes:
            item=read(episode)
            if item['status']!='passed' or item['actor_cuda'] or item['actor_torch_threads']!=1:raise ValueError('actor runtime failed')
            for block in item['blocks']:
                if sha(episode.parent/block['file'])!=block['sha256']:raise ValueError('raw replay block changed')
        updates[arm]=report['optimizer_updates']
    return dict(status='api_and_all_files_verified',mode='smoke',kernel_ref=meta['ref'],kernel_id=meta['id'],version=1,
        verified_matches=8,optimizer_updates=updates,gpu_uuid=env['gpu_uuid'],performance_samples_added=0,main_started=False,
        output_bytes=sum(p.stat().st_size for p in root.rglob('*') if p.is_file()),raw_files=len(inv),
        archive_inventory_sha256=sha(archive/'archive_inventory.json'),receipt_sha256=sha(root/'smoke_verification.json'),run_root=str(root.resolve()))
