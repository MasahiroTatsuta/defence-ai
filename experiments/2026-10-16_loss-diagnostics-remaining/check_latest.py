"""終了済み全8版の最新コード/CPU/offline/出力一覧/ログをGET再照合。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import urllib.parse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=ROOT/'experiments/2026-10-16_loss-diagnostics-retry2'
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API,get,token,fetch_files


def read(p):return json.loads(p.read_text())
def code(nb):return [''.join(c['source']) if isinstance(c['source'],list) else c['source'] for c in nb['cells'] if c['cell_type']=='code']


def check(n):
    spec=read(SOURCE/'campaign.json');job=spec['jobs'][n-1];archive=SOURCE/f'job{n:02d}/recovered'
    report=read(archive.parent/'recovery_report.json');slug=report['kernel_ref'].split('/')[1];credential=token()
    query=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=slug))
    pulled=get(API+'/kernels/pull?'+query,credential);m=pulled['metadata']
    status=get(API+'/kernels/status?'+query,credential)
    assert status['status']=='complete' and m['currentVersionNumber']==1 and m['id']==report['kernel_id']
    assert m['isPrivate'] and all(m[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    assert m['dockerImage']==spec['docker_image'] and m['datasetDataSources']==[spec['dataset_input']]
    inputs={spec['kernel_input']} | {read(SOURCE/f'job{i:02d}/recovery_report.json')['kernel_ref'] for i in job['requires']}
    assert set(m['kernelDataSources'])==inputs and not m['competitionDataSources'] and not m['modelDataSources']
    assert code(json.loads(pulled['blob']['source']))==code(read(archive/'notebook.ipynb'))==code(read(ROOT/job['notebook']))
    files,log=fetch_files('masahirotatsuta',slug,credential)
    rows=[{k:v for k,v in r.items() if 'url' not in k.lower()} for r in files if (r.get('fileName') or r.get('fileNameNullable') or '').startswith(job['run_prefix'])]
    key=lambda r:r.get('fileName') or r['fileNameNullable']
    assert sorted(rows,key=key)==sorted(read(archive/'output-index.json'),key=key)
    assert json.loads(log or '[]')==read(archive/'kernel-log.json')
    return dict(job=n,kernel=report['kernel_ref'],version=1,kernel_id=m['id'],status='complete',
        saved_code_cpu_offline_image_input_and_output_index_log_verified=True)


if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=4) as pool:jobs=list(pool.map(check,range(1,9)))
    result=dict(status='all_eight_saved_versions_unchanged',checked_at=datetime.now(timezone.utc).isoformat(),jobs=jobs,remote_mutations=0)
    (HERE/'latest_consistency.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('最新GET：全8版のコード/設定/出力一覧/ログが回収原本と一致')
