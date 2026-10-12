"""旧180正式原票だけを再検査・参照。別processで元の検査器を使う。"""
import subprocess
import sys
import urllib.parse
from common import *

OLD = ROOT/'experiments/2026-10-12_v110-baseline'
SPEED = ROOT/'experiments/2026-10-12_v110-static-mask-recovery'


def original_report(index):
    code = '''import sys,json
sys.path.insert(0,sys.argv[1])
from common import plan
from verify_job import verify_job
print(json.dumps(verify_job(plan()['jobs'][int(sys.argv[2])-1]),allow_nan=False))
'''
    result = subprocess.run([sys.executable, '-c', code, str(OLD), str(index)], cwd=ROOT,
                            capture_output=True, text=True, timeout=120)
    if result.returncode:
        raise RuntimeError('旧正式原票の独立検査に失敗: job'+str(index))
    report=json.loads(result.stdout)
    assert report == read(OLD/f'job{index:02d}/recovery_report.json')
    return report


def prepare():
    sys.path.insert(0,str(ROOT/'kaggle_nb'))
    from fetch_kernel import API,get,token
    original=read(OLD/'campaign.json')
    shortening=read(SPEED/'verification.json')
    assert shortening['status']=='all_static_mask_diagnostics_independently_verified'
    assert shortening['completed_cold_actions']==shortening['completed_matches']==8
    assert shortening['identical_whole_pairs']==4 and shortening['match_errors']==0
    proof=dict(status='180_original_formal_matches_reverified',original_campaign_sha256=sha(OLD/'campaign.json'),
        shortening_proof_sha256=sha(SPEED/'verification.json'),verified_matches=180,historical_known_match_failures=1,
        excluded_partial_completed_matches=15,jobs={},original_source_sha256={p.name:sha(p) for p in OLD.glob('*.py')})
    tok=token()
    for job in original['jobs'][:6]:
        report=original_report(job['job'])
        query=urllib.parse.urlencode(dict(user_name=OWNER,kernel_slug=job['slug']))
        pulled=get(API+'/kernels/pull?'+query,tok)
        status=get(API+'/kernels/status?'+query,tok)
        m=pulled['metadata']
        assert status['status']=='complete' and m['currentVersionNumber']==1
        assert m['id']==read(OLD/job['name']/'launch/accepted.json')['kernel_id']
        assert m['isPrivate'] and not any(m[k] for k in ('enableGpu','enableTpu','enableInternet'))
        assert m['dockerImage']==original['docker_image']
        assert m['kernelDataSources']==[original['kernel_input']] and m['datasetDataSources']==[original['dataset_input']]
        assert code_hashes(json.loads(pulled['blob']['source']))==code_hashes(read(ROOT/job['notebook']))
        save(HERE/'reused'/job['name']/'latest-api.json',dict(observed_at=stamp(),metadata=m,status=status,
            source_code_sha256=code_hashes(json.loads(pulled['blob']['source']))))
        proof['jobs'][str(job['job'])]=dict(original_report_sha256=sha(OLD/job['name']/'recovery_report.json'),
            inventory_sha256=report['inventory_sha256'],kernel_id=m['id'],version=1,
            notebook_sha256=sha(ROOT/job['notebook']),completed_matches_verified=30)
        print('再利用の正式原票・live保存版再検査:',job['name'],'30戦',flush=True)
    save(HERE/'reuse_proof.json',proof)


def verify_reused(job):
    campaign=plan()
    proof=read(HERE/'reuse_proof.json')
    assert sha(HERE/'reuse_proof.json')==campaign['reuse_proof_sha256']
    assert sha(SPEED/'verification.json')==campaign['shortening_proof_sha256']==proof['shortening_proof_sha256']
    assert sha(OLD/'campaign.json')==proof['original_campaign_sha256']
    for name,digest in proof['original_source_sha256'].items():
        assert sha(OLD/name)==digest,name
    index=job['job']
    saved=proof['jobs'][str(index)]
    assert sha(OLD/job['name']/'recovery_report.json')==saved['original_report_sha256']
    assert sha(ROOT/job['notebook'])==saved['notebook_sha256']
    report=original_report(index)
    assert report['inventory_sha256']==saved['inventory_sha256']
    assert [m['card'] for m in report['matches']]==job['schedule']
    assert report['runtime_sha256']==campaign['runtime_sha256']
    assert report['input_manifest_sha256']==campaign['bundle_manifest_sha256']
    return dict(report,campaign_id=campaign['campaign_id'],reused_original_formal_matches=True,
        original_campaign_id=read(OLD/'campaign.json')['campaign_id'],
        original_report_sha256=saved['original_report_sha256'])


if __name__=='__main__':
    prepare()
