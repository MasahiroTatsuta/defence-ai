"""全完了後のAPI再照合と提出ZIPの最終集約。stdlibのみ。"""
import ast
import csv
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
import urllib.parse
import zipfile

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
RUNTIME=ROOT/'experiments/2026-10-18_experimental-zips-retry1'
TIMING=ROOT/'experiments/2026-10-17_cpu-timing-resume'
def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):Path(path).write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n')
def codes(nb):return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']

def main():
    assert read(RUNTIME/'watch_state.json')['status']=='complete','recover every launched ZIP job first'
    # The separate diagnostic triple does not change the completed ZIP evidence.
    triple_state=read(TIMING/'resume_watch_state.json')
    spec=read(RUNTIME/'campaign.json');reports=[];raw_count=raw_bytes=api_outputs=0;rows=[];live=[]
    sys.path.insert(0,str(ROOT/'kaggle_nb'))
    from fetch_kernel import API,get,token
    credential=token();snap=HERE/'live_recheck';snap.mkdir(exist_ok=True)
    for job in spec['jobs']:
        dest=RUNTIME/f"job{job['job']:02d}";report=read(dest/'recovery_report.json');audit=read(dest/'audit.json')
        assert report['status']=='api_and_all_files_verified' and audit['status']=='passed' and report['verified_matches']==len(job['schedule'])
        assert audit['raw_inventory_sha256']==sha(dest/'recovered/inventory.json')
        inventory=read(dest/'recovered/inventory.json');raw_count+=len(inventory);raw_bytes+=sum(i['bytes'] for i in inventory.values())
        api_outputs+=len(read(dest/'recovered/output-list.json'))
        execution=read(dest/'execution.json');query=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=execution['slug']))
        pulled=get(API+'/kernels/pull?'+query,credential);status=get(API+'/kernels/status?'+query,credential);meta=pulled['metadata']
        assert status['status']=='complete' and meta['currentVersionNumber']==1 and meta['id']==report['kernel_id'] and meta['isPrivate']
        assert meta['dockerImage']==spec['docker_image'] and all(meta[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
        request=read(dest/'request.json')
        assert set(meta['kernelDataSources'])==set(request['kernelDataSources']) and meta['datasetDataSources']==[spec['dataset_input']]
        assert codes(json.loads(pulled['blob']['source']))==codes(read(ROOT/job['notebook']))
        save(snap/f"job{job['job']:02d}_metadata.json",meta);save(snap/f"job{job['job']:02d}_status.json",status)
        (snap/f"job{job['job']:02d}_notebook.ipynb").write_text(pulled['blob']['source'])
        live.append(dict(job=job['job'],ref=meta['ref'],version=1,kernel_id=meta['id'],status='complete',code_cpu_offline_inputs_equal=True))
        reports.append(report)
        for card,result in zip(job['schedule'],report['matches']):
            assert result['card']==card and result['status']=='passed'
            rows.append(dict(arm=job['arm'],card_id=card['card_id'],opponent=card['opponent'],color=card['color'],seed=card['seed'],
                own_score=result['scores'][card['color']],max_response_seconds=max(result['max_action_seconds'].values()),
                max_with_factory_seconds=max(result['factory_inclusive_max'].values()),peak_rss_bytes=result['peak_rss_bytes'],
                forward_calls=sum(result['forward_calls'].values()),cold_loads=sum(result['cold_loads'].values())))
    assert len(rows)==14 and raw_count==api_outputs+20
    packages={}
    for arm,item in spec['packages'].items():
        path=ROOT/item['path'];desktop=Path(item['desktop_path']);selected=[r for r in rows if r['arm']==arm]
        assert len(selected)==7 and sha(path)==sha(desktop)==item['zip_sha256'] and path.stat().st_size==item['zip_bytes']<=64000000
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None and len(archive.namelist())==len(set(archive.namelist()))==13
            assert {n:hashlib.sha256(archive.read(n)).hexdigest() for n in archive.namelist()}==item['files_sha256']
        packages[arm]=dict(name=path.name,path=item['path'],desktop_path=str(desktop),sha256=sha(path),bytes=path.stat().st_size,
            verified_matches=7,error_matches=0,submission_zip_offline_verified=True,performance_verified=False,submitted=False,
            max_response_seconds=max(r['max_response_seconds'] for r in selected),
            max_factory_inclusive_seconds=max(r['max_with_factory_seconds'] for r in selected),
            peak_rss_bytes=max(r['peak_rss_bytes'] for r in selected),forward_calls=sum(r['forward_calls'] for r in selected),
            cold_loads=sum(r['cold_loads'] for r in selected))
    with (HERE/'matches.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    result=dict(status='all_actual_zip_matches_api_recovered_and_audited',observed_at_utc=datetime.now(timezone.utc).isoformat(),
        packages=packages,verified_matches=14,error_matches=0,raw_files=raw_count,api_outputs=api_outputs,raw_bytes=raw_bytes,
        live_rechecked=live,performance_samples_added=0,performance_verified=False,submitted=False,
        previous_278_partial_match_not_reused=True,original_274_still_failed=True,
        max_response_seconds=max(r['max_response_seconds'] for r in rows),max_factory_inclusive_seconds=max(r['max_with_factory_seconds'] for r in rows),
        peak_rss_bytes=max(r['peak_rss_bytes'] for r in rows),forward_calls=sum(r['forward_calls'] for r in rows),cold_loads=sum(r['cold_loads'] for r in rows),
        local_model_loading=False,free_disk_bytes=shutil.disk_usage(ROOT).free,
        fixed_cpu_binding_sha256=spec['cpu_binding']['binding_sha256'],source_campaign_sha256=sha(RUNTIME/'campaign.json'),
        remaining_triple_status_at_zip_recheck=triple_state['status'],
        remaining_triple_has_separate_report=True,
        source_reports=[str((RUNTIME/f"job{j['job']:02d}/recovery_report.json").relative_to(ROOT)) for j in spec['jobs']])
    assert result['free_disk_bytes']>=10*1024**3
    save(HERE/'completion.json',result)
    print(json.dumps(dict(status=result['status'],matches=14,packages=packages,raw_files=raw_count,raw_bytes=raw_bytes),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
