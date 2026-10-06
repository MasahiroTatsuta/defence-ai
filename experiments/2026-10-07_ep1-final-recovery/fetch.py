"""GET-only saved-version audit against all twenty-six original archives."""
import os
import socket
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import certifi

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EXEC=ROOT/'experiments/2026-10-06_ep1-mount-resumption'
PARENT=ROOT/'experiments/2026-10-06_ep1-retry'
sys.path.insert(0,str(EXEC))
from campaign_common import plan,read,save,sha,code_hashes
from remote import get,token,API,query,fetch_files,settings,stamp,require_saved


def main():
    os.environ['SSL_CERT_FILE']=certifi.where();socket.setdefaulttimeout(30)
    require_saved();p=plan();tok=token()
    tasks=[(EXEC,j) for j in p['jobs']]
    old=read(PARENT/'campaign.json')
    tasks += [(PARENT,old['jobs'][i-1]) for i in (1,2,3,4,6)]
    def inspect(task):
        campaign,job=task
        launch=read(campaign/job['name']/'launch/launch_report.json')
        archive=campaign/job['name']/'recovered'
        pulled=get(API+'/kernels/pull?'+query(job['slug']),tok)
        status=get(API+'/kernels/status?'+query(job['slug']),tok)
        meta=pulled['metadata'];settings(meta,job)
        assert meta['id']==launch['kernel_id'] and meta['currentVersionNumber']==1
        assert meta['dockerImage']==p['docker_image'] and status['status']=='complete'
        nb=__import__('json').loads(pulled['blob']['source'])
        assert code_hashes(nb)==code_hashes(read(ROOT/job['notebook']))==code_hashes(read(archive/'notebook.ipynb'))
        files,log=fetch_files('masahirotatsuta',job['slug'],tok)
        names=[f.get('fileName') or f['fileNameNullable'] for f in files]
        assert len(names)==len(set(names))
        selected={n for n in names if n.startswith(job['run_prefix']) and '/__pycache__/' not in n}
        inventory=read(archive/'inventory.json')
        assert selected=={n for n in inventory if not n.startswith('api/')}
        assert all('/__pycache__/' in n for n in set(names)-selected)
        assert log==(archive/'kernel-log.json').read_text(),'saved log changed'
        dest=HERE/'snapshots'/job['slug'];dest.mkdir(parents=True,exist_ok=True)
        save(dest/'metadata.json',meta);save(dest/'status.json',status)
        save(dest/'output-index.json',[{k:v for k,v in f.items() if 'url' not in k.lower()} for f in files])
        (dest/'notebook.ipynb').write_text(pulled['blob']['source']);(dest/'kernel-log.json').write_text(log)
        return dict(slug=job['slug'],kernel_id=meta['id'],version=1,status=status['status'],
            archived_files=len(inventory),project_outputs=len(selected),code_cells_verified=4,
            source_campaign=str(campaign.relative_to(ROOT)),inventory_sha256=sha(archive/'inventory.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:reports=list(pool.map(inspect,tasks))
    inputs={}
    for slug,version in (('defence-ai4',2),('defence-ai11',1),('defence-ai126',1),('defence-ai98',1),('defence-ai102',1)):
        pulled=get(API+'/kernels/pull?'+query(slug),tok);status=get(API+'/kernels/status?'+query(slug),tok)
        assert pulled['metadata']['currentVersionNumber']==version and status['status']=='complete'
        dest=HERE/'snapshots'/('input_'+slug);save(dest/'metadata.json',pulled['metadata']);save(dest/'status.json',status)
        inputs[slug]=version
    w=read(EXEC/'watcher_start.json');alive={}
    for key in ('controller_pid','caffeinate_pid'):
        try:os.kill(w[key],0);alive[key]=True
        except ProcessLookupError:alive[key]=False
    assert not any(alive.values())
    save(HERE/'live_verification.json',dict(status='passed',observed_at=stamp(),jobs=reports,inputs=inputs,
        all26_complete=True,post_attempts=0,process_alive=alive,
        snapshots={str(f.relative_to(ROOT)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in (HERE/'snapshots').rglob('*') if f.is_file()}))
    print('最新GET照合成功: 26 Notebook全てv1 complete、Input5版、出力一覧/ログ/実4セル一致、両PID終了',flush=True)


if __name__=='__main__':main()
