"""GET-only live audit; preserve original error archive and POST locks."""
import os
import sys
import socket
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import certifi
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-07_ep2-execution'
sys.path.insert(0,str(CAMPAIGN))
from campaign_common import plan,read,save,sha,code_hashes
from remote import require_saved,current,fetch_files,token,API,get,query,stamp,settings


def main():
    os.environ['SSL_CERT_FILE']=certifi.where();socket.setdefaulttimeout(30)
    require_saved();p=plan();tok=token()
    jobs=[j for j in p['jobs'] if (CAMPAIGN/j['name']/'launch/launch_report.json').exists()]
    assert [j['job'] for j in jobs]==[1,2,3]
    def inspect(job):
        dest=CAMPAIGN/job['name'];saved=dest/'recovered'
        before={str(f.relative_to(dest)):sha(f) for f in saved.rglob('*') if f.is_file()}
        status,pulled=current(job,tok);expected='error' if job['job']==3 else 'complete'
        assert status['status']==expected
        # Outputs are already fully downloaded. Audit all stored bytes and
        # archive originals; live metadata may include mutable profile fields.
        inventory=read(saved/'inventory.json')
        for name,pin in inventory.items():
            path=saved/name[4:] if name.startswith('api/') else saved/'files'/name
            assert path.stat().st_size==pin['bytes'] and sha(path)==pin['sha256']
        runs=list((saved/'files').glob(job['run_prefix']+'*'));assert len(runs)==1
        run=runs[0]
        assert {str(f.relative_to(dest)):sha(f) for f in saved.rglob('*') if f.is_file()}==before,'original archive changed'
        launch=read(dest/'launch/launch_report.json');meta=pulled['metadata'];settings(meta,job)
        assert meta['id']==launch['kernel_id'] and meta['currentVersionNumber']==1 and meta['dockerImage']==p['docker_image']
        req=read(dest/'launch/request.json')
        assert req['dockerImage']==p['docker_image'] and req['sessionTimeoutSeconds']==21600
        assert req['dockerImagePinningType']=='original'
        assert __import__('hashlib').sha256(json.dumps(req,ensure_ascii=False).encode()).hexdigest()==launch['request_sha256']
        assert code_hashes(json.loads(pulled['blob']['source']))==code_hashes(read(ROOT/job['notebook']))==code_hashes(read(saved/'notebook.ipynb'))
        files,log=fetch_files('masahirotatsuta',job['slug'],tok)
        names=[f.get('fileName') or f['fileNameNullable'] for f in files];assert len(names)==len(set(names))
        selected={n for n in names if n.startswith(job['run_prefix']) and '/__pycache__/' not in n}
        assert selected=={n for n in inventory if not n.startswith('api/')}
        assert all('/__pycache__/' in n for n in set(names)-selected)
        assert log==(saved/'kernel-log.json').read_text()
        output=HERE/'snapshots'/job['slug']
        save(output/'metadata.json',meta);save(output/'status.json',status)
        save(output/'output-index.json',[{k:v for k,v in f.items() if 'url' not in k.lower()} for f in files])
        (output/'notebook.ipynb').write_text(pulled['blob']['source']);(output/'kernel-log.json').write_text(log)
        old_meta=read(saved/'metadata.json')
        return dict(job=job['job'],slug=job['slug'],version=1,kernel_id=meta['id'],status=status['status'],
            archive_files=len(inventory),project_outputs=len(selected),archive_bytes=sum(v['bytes'] for v in inventory.values()),
            inventory_sha256=sha(saved/'inventory.json'),archive_unchanged=True,saved_code_cells_verified=4,run_id=run.name,
            live_mutable_metadata_fields_changed=[k for k in sorted(old_meta.keys()|meta.keys()) if old_meta.get(k)!=meta.get(k)])
    with ThreadPoolExecutor(max_workers=3) as pool:reports=list(pool.map(inspect,jobs))
    owned=[]
    import urllib.parse
    for page in range(1,21):
        rows=get(API+'/kernels/list?'+urllib.parse.urlencode(dict(group='profile',user='masahirotatsuta',page=page,pageSize=100)),tok)
        assert isinstance(rows,list);save(HERE/'snapshots'/f'owned-{page}.json',rows)
        if not rows:break
        owned.extend(rows)
    else:raise AssertionError('owned listing incomplete')
    refs={r['ref'] for r in owned}
    assert not ({'masahirotatsuta/'+j['slug'] for j in p['jobs'][3:]} & refs)
    inputs={}
    for slug,version in (('defence-ai4',2),('defence-ai11',1),('defence-ai173',1),('defence-ai174',1)):
        pulled=get(API+'/kernels/pull?'+query(slug),tok);s=get(API+'/kernels/status?'+query(slug),tok)
        assert pulled['metadata']['currentVersionNumber']==version and s['status']=='complete'
        save(HERE/'snapshots'/('input-'+slug)/'metadata.json',pulled['metadata']);save(HERE/'snapshots'/('input-'+slug)/'status.json',s)
        inputs[slug]=version
    w=read(CAMPAIGN/'watcher_start.json');alive={}
    for key in ('controller_pid','caffeinate_pid'):
        try:os.kill(w[key],0);alive[key]=True
        except ProcessLookupError:alive[key]=False
    assert not any(alive.values())
    for name in ('controller_state.json','aggregate.json','watcher_start.json'):
        save(HERE/name,read(CAMPAIGN/name))
    save(HERE/'live_verification.json',dict(status='passed',observed_at=stamp(),campaign_id=p['campaign_id'],jobs=reports,
        inputs=inputs,all29_unstarted_slugs_absent=True,POST_attempts=0,process_alive=alive,
        snapshots={str(f.relative_to(ROOT)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in (HERE/'snapshots').rglob('*') if f.is_file()}))
    print('GET照合:193/194 complete・195 error、414原本SHA不変、196..224未開始、両PID終了。POST0。',flush=True)


if __name__=='__main__':main()
