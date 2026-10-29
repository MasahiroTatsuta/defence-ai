"""凍結済みCPU段階の4セル/全予約/原票カードをPOST前に独立確認。"""
import ast,base64,gzip,hashlib,json,sys,tempfile
from pathlib import Path

def verify(root):
    root=Path(root).resolve();sys.path.insert(0,str(root))
    from common import read,save,sha
    import build,resources
    spec=read(root/'campaign.json');manifest=read(root/'build_manifest.json');plan=read(root/'implementation/plan.json')
    assert manifest['campaign_sha256']==sha(root/'campaign.json') and spec['plan_sha256']==sha(root/'implementation/plan.json')
    for n,h in manifest['sources_sha256'].items():assert sha(root/n)==h
    for n,h in spec['implementation_files'].items():assert sha(root/'implementation'/n)==h
    for n,h in manifest['data_sha256'].items():assert sha(root/n)==h
    assert len(plan['cards'])==spec['planned_matches']=={'resource':30,'exploration':240,'confirmation':540}[spec['phase']]
    assert plan['variants']['R0']==read(Path(__file__).parent/'legacy_plan.json')['variants']['F']
    for a in ('Ctrain','O1_raw'):
        assert {k for k in plan['variants'][a] if plan['variants'][a][k]!=plan['variants']['R0'][k]}=={'model.pth','checkpoint.json'}
        assert plan['agent_configs'][a]==plan['agent_configs']['R0']
    state=dict(jobs={j['id']:dict(attempts=[]) for j in spec['jobs']});reserve=resources.reserve(spec,state)
    assert reserve['fits'] and reserve['total_reserved_bytes']<=10*1024**3
    assert reserve['components']['normal_jobs']==sum(j['all_raw_lease_bytes'] for j in spec['jobs'])
    assert spec['normal_parallel']==spec['self_live_max']==5
    for stage in {j['stage'] for j in spec['jobs']}:
        js=[j for j in spec['jobs'] if j['stage']==stage];assert len(js[0]['cards'])==3
        for j in js[1:]:assert js[0]['id'] in j['requires']
    assert {c['card_id'] for j in spec['jobs'] for c in j['cards']}=={c['card_id'] for c in plan['cards']}
    for j in spec['jobs']:
        assert len(j['cards'])<=12 and len(j['cards'])%3==0
        if j['stage']=='guard':assert {x['id'] for x in spec['jobs'] if x['stage']=='main'}<=set(j['requires'])
    with tempfile.TemporaryDirectory() as tmp:
        r=dict(gates={},allocation=dict(status='reserved',plan_sha256=spec['plan_sha256'],build_manifest_sha256=spec['implementation_build_sha256'],total_reserved_bytes=reserve['total_reserved_bytes'],components=reserve['components'],deadline_utc=spec['stage_deadline_utc']))
        build.notebook(spec,spec['jobs'][0],r,Path(tmp));nb=read(Path(tmp)/'notebook.ipynb');assert len(nb['cells'])==4
        for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
        prefix=nb['cells'][0]['source'].split("import hashlib,json,os,shutil,sys,time,uuid")[0];scope={};exec(prefix,scope)
        assert scope['SPEC']=={k:v for k,v in spec.items() if k not in ('jobs','authorized_job_ids')}
        assert scope['JOB']==spec['jobs'][0] and scope['ALLOCATION']==r['allocation']
        assert {n:hashlib.sha256(v.encode()).hexdigest() for n,v in scope['IMPLEMENTATION_FILES'].items()}==spec['implementation_files']
    assert not any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules)
    result=dict(status='passed',native=False,build_manifest_sha256=sha(root/'build_manifest.json'),checks=['fixed three arms and phase N','theta-only members/config','all present/future/failure reservations','first triple prerequisites per stage','lossless four saved cells','no local ML/native'])
    save(root/'verification.json',result);return result

if __name__=='__main__':print(verify(sys.argv[1]))
