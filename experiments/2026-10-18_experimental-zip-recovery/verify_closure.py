"""今回起動した7保存版の最終状態と実4セルを再GETし、旧回収原本と別保存。"""
import ast
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import urllib.parse

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API,get,token
def read(path):return json.loads(Path(path).read_text())
def save(path,value):path.write_text(json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
def codes(nb):
    assert nb['metadata']['kernelspec']['name']=='python3'
    result=[ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']
    assert len(result)==4;return result

def main():
    targets=[]
    for runtime,numbers in [('2026-10-17_cpu-timing-resume',[1,2]),('2026-10-17_experimental-zips',[1]),('2026-10-18_experimental-zips-retry1',[1,2,3,4])]:
        path=ROOT/'experiments'/runtime;campaign=read(path/'campaign.json')
        for n in numbers:
            dest=path/f'job{n:02d}';targets.append((dest,campaign,campaign['jobs'][n-1]))
    credential=token()
    def pull(target):
        dest,campaign,job=target;execution=read(dest/'execution.json')
        query=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=execution['slug']))
        return target,execution,get(API+'/kernels/pull?'+query,credential),get(API+'/kernels/status?'+query,credential)
    with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(pull,targets))
    out=HERE/'final_live_recheck';out.mkdir(exist_ok=False);reports=[]
    for (dest,campaign,job),execution,pulled,status in results:
        expected='error' if dest.parent.name=='2026-10-17_experimental-zips' else 'complete'
        meta=pulled['metadata'];request=read(dest/'request.json')
        assert status['status']==expected and meta['currentVersionNumber']==1 and meta['id']==read(dest/'response.json')['kernelId']
        assert meta['isPrivate'] and all(meta[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
        assert meta['dockerImage']==campaign['docker_image'] and set(meta['kernelDataSources'])==set(request['kernelDataSources'])
        assert meta['datasetDataSources']==[campaign['dataset_input']]
        assert codes(json.loads(pulled['blob']['source']))==codes(read(ROOT/job['notebook']))
        prefix=execution['slug'];save(out/(prefix+'_metadata.json'),meta);save(out/(prefix+'_status.json'),status)
        (out/(prefix+'_notebook.ipynb')).write_text(pulled['blob']['source'])
        reports.append(dict(kernel=meta['ref'],id=meta['id'],version=1,status=expected,code_cpu_offline_inputs_verified=True,
            prior_failure_retained=expected=='error'))
    result=dict(status='all_launched_versions_terminal_and_rechecked',checked_utc=datetime.now(timezone.utc).isoformat(),
        kernels=reports,running=0,recovery_pending=0,submitted=False,performance_samples_added=0,
        current_snapshots={p.name:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in out.iterdir()})
    save(HERE/'final_live_recheck.json',result)
    print(json.dumps(dict(status=result['status'],versions=len(reports),running=0,recovery_pending=0),ensure_ascii=False))

if __name__=='__main__':main()
