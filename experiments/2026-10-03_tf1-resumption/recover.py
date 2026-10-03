"""GET-only saved-version recovery via fetch_kernel; never starts a new batch."""
import argparse
import socket
import urllib.request
from common import *
import api
from fetch_kernel import fetch_files, get, token, API
from verify_results import verify_recovery,aggregate_recovered

def recover(batch):
    socket.setdefaulttimeout(30);spec=read(HERE/'manifest.json');validate_execution(spec)
    launch=read(HERE/f'batch{batch:02d}_launch/launch_report.json')
    assert launch['status']=='saved_version_verified' and launch['plan_id']==spec['plan_id']
    dest=HERE/f'batch{batch:02d}_recovered';check=HERE/f'batch{batch:02d}_recovery_checks'
    dest.mkdir(exist_ok=True);check.mkdir(exist_ok=True)
    tok=token();query=api.query(api.SLUG)
    pulled=get(API+'/kernels/pull?'+query,tok);meta=pulled['metadata'];api.settings(meta)
    assert meta['id']==launch['kernel_id'] and meta['currentVersionNumber']==batch
    assert code_hashes(json.loads(pulled['blob']['source']))==code_hashes(check_notebook(batch,spec))
    status=get(API+'/kernels/status?'+query,tok);save(check/'status.json',status)
    if status['status'] not in ('complete','error','cancelAcknowledged'):
        print('保存版',batch,'実行状態:',status['status'],'。回収・次回開始なし。');return
    if (HERE/f'batch{batch:02d}_recovery_report.json').exists():
        report=verify_recovery(batch,spec)
        assert read(HERE/f'batch{batch:02d}_recovery_report.json')==report
        print('既存回収を再検証。二重追加なし。');return
    save(dest/'kernel-metadata.json',meta)
    (dest/(api.SLUG+'.ipynb')).write_text(pulled['blob']['source'])
    files,log=fetch_files(api.OWNER,api.SLUG,tok)  # signed URL cache is not persisted
    selected=[f for f in files if (f.get('fileName') or f.get('fileNameNullable') or '').startswith(f'cpu_tf1_resume_b{batch:02d}_')
        and '/__pycache__/' not in (f.get('fileName') or f.get('fileNameNullable') or '')]
    names=[f.get('fileName') or f['fileNameNullable'] for f in selected]
    assert names and len(names)==len(set(names)) and len({n.split('/')[0] for n in names})==1
    assert all(not n.startswith('/') and '..' not in n.split('/') for n in names)
    save(check/'output-index.json',[{k:v for k,v in f.items() if 'url' not in k.lower()} for f in selected])
    (check/'run-id.txt').write_text(names[0].split('/')[0]+'\n')
    assert isinstance(log,str) and isinstance(json.loads(log),list)
    (dest/'kernel-log.json').write_text(log)
    (dest/'kernel-log.txt').write_text(''.join(r.get('data','') for r in json.loads(log)))
    for i,f in enumerate(selected,1):
        n=f.get('fileName') or f['fileNameNullable'];p=dest/'files'/n;p.parent.mkdir(parents=True,exist_ok=True)
        with urllib.request.urlopen(f.get('url') or f['urlNullable']) as response:
            data=response.read()
        if p.exists():assert p.read_bytes()==data,'saved output changed; preserve existing raw artifact'
        else:p.write_bytes(data)
        if i%25==0:print('取得:',i,'/',len(selected),flush=True)
    inventory={n:dict(bytes=(dest/'files'/n).stat().st_size,sha256=sha(dest/'files'/n)) for n in names}
    for n in (api.SLUG+'.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt'):
        p=dest/n;inventory['api/'+n]=dict(bytes=p.stat().st_size,sha256=sha(p))
    save(check/'inventory.json',inventory)
    if status['status']!='complete':
        state=read(dest/'files'/names[0].split('/')[0]/'summary.json')
        save(check/'incomplete_report.json',dict(status='failed_incomplete_recovered',batch=batch,
            plan_id=spec['plan_id'],api_status=status['status'],run_status=state['status'],
            completed_matches_observed=len(state['matches']),error_matches=state['error_matches'],
            performance_status='not_evaluable',next_batch_allowed=False,auto_adopt=False))
        print('失敗原票を保存。性能・次回開始は未許可。');return
    report=verify_recovery(batch,spec);save(HERE/f'batch{batch:02d}_recovery_report.json',report)
    aggregate=aggregate_recovered(batch,spec);save(HERE/f'aggregate_through_{batch:02d}.json',aggregate)
    print('回収完了:',batch,'累計',aggregate['completed_matches'],'/160、性能:',aggregate['primary'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--batch',required=True,type=int,choices=range(1,20))
    recover(parser.parse_args().batch)
