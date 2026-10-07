"""GET-only audit of completed outputs; leave the live watcher/archives intact."""
import json
import os
import socket
import sys
import urllib.parse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import certifi
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-07_ep2-checker-resumption'
sys.path.insert(0,str(CAMPAIGN))
from campaign_common import plan,read,save,sha,code_hashes
from remote import require_saved,current,fetch_files,token,get,API,query,settings,stamp,OWNER


def main():
    assert sys.version_info[:2]==(3,10)
    assert not (HERE/'live_verification.json').exists(),'use a new snapshot, never rewrite a sealed audit'
    os.environ['SSL_CERT_FILE']=certifi.where();socket.setdefaulttimeout(30)
    require_saved();p=plan();tok=token()
    jobs=[j for j in p['jobs'] if (CAMPAIGN/j['name']/'recovery_report.json').exists()]
    assert [j['job'] for j in jobs]==[1,2,3], 'fixed audit cutoff: six completed readonly matches'
    save(HERE/'cutoff.json',dict(observed_at=stamp(),campaign_id=p['campaign_id'],jobs=[j['job'] for j in jobs],
        watcher_continues=True,POST_attempts_by_this_audit=0))
    def inspect(job):
        base=CAMPAIGN/job['name'];archive=base/'recovered';inventory=read(archive/'inventory.json')
        before={n:v['sha256'] for n,v in inventory.items()}
        for n,v in inventory.items():
            f=archive/n[4:] if n.startswith('api/') else archive/'files'/n
            assert f.stat().st_size==v['bytes'] and sha(f)==v['sha256'],n
        status,pull=current(job,tok);meta=pull['metadata'];settings(meta,job)
        assert status['status']=='complete' and meta['currentVersionNumber']==1 and meta['dockerImage']==p['docker_image']
        assert code_hashes(json.loads(pull['blob']['source']))==code_hashes(read(ROOT/job['notebook']))==code_hashes(read(archive/'notebook.ipynb'))
        launch=read(base/'launch/launch_report.json');assert meta['id']==launch['kernel_id']
        files,log=fetch_files(OWNER,job['slug'],tok)
        names=[f.get('fileName') or f['fileNameNullable'] for f in files]
        assert len(names)==len(set(names))
        selected={n for n in names if n.startswith(job['run_prefix']) and '/__pycache__/' not in n}
        assert selected=={n for n in inventory if not n.startswith('api/')}
        assert all('/__pycache__/' in n for n in set(names)-selected)
        assert log==(archive/'kernel-log.json').read_text()
        for n,h in before.items():assert sha(archive/n[4:] if n.startswith('api/') else archive/'files'/n)==h
        out=HERE/'snapshots'/job['slug'];save(out/'metadata.json',meta);save(out/'status.json',status)
        save(out/'output-index.json',[{k:v for k,v in f.items() if 'url' not in k.lower()} for f in files])
        (out/'notebook.ipynb').write_text(pull['blob']['source']);(out/'kernel-log.json').write_text(log)
        old=read(archive/'metadata.json')
        return dict(job=job['job'],slug=job['slug'],version=1,kernel_id=meta['id'],status=status['status'],
            inventory_sha256=sha(archive/'inventory.json'),archive_files=len(inventory),project_outputs=len(selected),
            archive_bytes=sum(v['bytes'] for v in inventory.values()),archive_unchanged=True,saved_source_image_settings_verified=True,
            live_mutable_metadata_fields_changed=[k for k in sorted(meta.keys()|old.keys()) if meta.get(k)!=old.get(k)])
    with ThreadPoolExecutor(max_workers=3) as pool:reports=list(pool.map(inspect,jobs))
    owned=[]
    for page in range(1,21):
        rows=get(API+'/kernels/list?'+urllib.parse.urlencode(dict(group='profile',user=OWNER,page=page,pageSize=100)),tok)
        assert isinstance(rows,list);save(HERE/'snapshots'/f'owned-{page}.json',rows)
        if not rows:break
        owned.extend(rows)
    else:raise AssertionError('owned listing incomplete')
    refs={r['ref'] for r in owned}
    assert all(r.startswith(OWNER+'/') for r in refs)
    assert {OWNER+'/'+j['slug'] for j in jobs}|{OWNER+'/defence-ai4',OWNER+'/defence-ai11'}<=refs
    running=[]
    for job in p['jobs']:
        launch=CAMPAIGN/job['name']/'launch/launch_report.json'
        if launch.exists() and job not in jobs:
            status,pull=current(job,tok)
            save(HERE/'snapshots'/job['slug']/'metadata.json',pull['metadata'])
            save(HERE/'snapshots'/job['slug']/'status.json',status)
            running.append(dict(job=job['job'],slug=job['slug'],version=1,status=status['status'],kernel_id=pull['metadata']['id']))
    inputs={}
    for slug,version in [('defence-ai4',2),('defence-ai11',1)]+[(f'defence-ai{i}',1) for i in range(173,177)]:
        pull=get(API+'/kernels/pull?'+query(slug),tok);status=get(API+'/kernels/status?'+query(slug),tok)
        assert pull['metadata']['currentVersionNumber']==version and status['status']=='complete'
        save(HERE/'snapshots'/('input-'+slug)/'metadata.json',pull['metadata']);save(HERE/'snapshots'/('input-'+slug)/'status.json',status)
        inputs[slug]=version
    alive={};watch=read(CAMPAIGN/'watcher_start.json')
    for key in ('controller_pid','caffeinate_pid'):
        try:os.kill(watch[key],0);alive[key]=True
        except ProcessLookupError:alive[key]=False
    for name in ('controller_state.json','aggregate.json','watcher_start.json'):
        save(HERE/name,read(CAMPAIGN/name))
    save(HERE/'live_verification.json',dict(status='passed',observed_at=stamp(),campaign_id=p['campaign_id'],jobs=reports,
        other_launched_jobs=running,inputs=inputs,POST_attempts=0,process_alive=alive,
        planned_slugs_present_at_owned_snapshot=[j['slug'] for j in p['jobs'] if OWNER+'/'+j['slug'] in refs],
        planned_slugs_absent_at_owned_snapshot=[j['slug'] for j in p['jobs'] if OWNER+'/'+j['slug'] not in refs],
        source_sha256=sha(Path(__file__)),
        snapshots={str(f.relative_to(ROOT)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in (HERE/'snapshots').rglob('*') if f.is_file()}))
    print('GET照合合格:196〜198 complete、全原本SHA/版/コード/image/設定/出力一覧/ログ一致。監視は継続。',flush=True)


if __name__=='__main__':main()
