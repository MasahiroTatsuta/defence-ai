"""worker上の厳密検査と、回収後のファイル照合を分ける。"""
from pathlib import Path
import sys

from evidence import digest, read, save, sha
from diagnose import diagnose, select_branch
from verify_pair import verify_pair


def safe(root, name):
    assert isinstance(name, str) and name and not Path(name).is_absolute() and '..' not in Path(name).parts
    path = root/name
    assert path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()), name
    return path


def inventories(root, spec):
    for name, expected in spec['helpers_sha256'].items(): assert sha(safe(root, 'helpers/'+name)) == expected
    if (root/'evidence_inventory.json').exists():
        inventory = read(root/'evidence_inventory.json')
        actual = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts
                  and p.name not in ('summary.json','phase1_receipt.json','evidence_inventory.json','complete.log')}
        assert set(inventory) == actual, 'missing/extra saved output'
        for name, expected in inventory.items(): assert sha(safe(root,name)) == expected, name
    assert read(root/'environment.json') == spec['bundle_environment']
    assert sha(safe(root,'submission/'+spec['l50_zip_name'])) == spec['l50_zip_sha256']


def pairs_for(root, job):
    for index in range(0,len(job['cards']),2):
        cards = job['cards'][index:index+2]
        paths = [root/'matches'/(c['phase']+'_'+c['pair_id']+'_'+c['variant']) for c in cards]
        for path,card in zip(paths,cards):
            assert read(path/'card.json') == card == read(path/'metrics.json')['card']
        yield index//2+1, paths


def check_job(root, spec, rerun):
    root = Path(root)
    assert read(root/'campaign.json') == spec
    job = read(root/'job.json'); assert job == spec['jobs'][job['job']-1]
    expected_dirs={c['phase']+'_'+c['pair_id']+'_'+c['variant'] for c in job['cards']}
    assert {p.name for p in (root/'matches').iterdir() if p.is_dir()}==expected_dirs, 'unplanned/missing match directory'
    state=read(root/'summary.json')
    assert state['status'] in ('pairs_complete','job_complete_pending_recovery')
    assert state['completed_pairs']==[f'pair_{i+1}.json' for i in range(len(job['cards'])//2)] and state['active_match'] is None
    inventories(root,spec)
    reports = []
    for index, (a,b) in pairs_for(root,job):
        previous = read(root/f'pair_{index}.json')
        assert previous['status'] == 'passed' and previous['native_execution_verified']
        assert previous['verification_python'][:2] == [3,10] and previous['exact'] and previous['float_tolerance'] == 0
        for name, expected in previous['evidence_sha256'].items():
            assert sha(safe(root/'matches',name)) == expected, name
        if rerun:
            actual = verify_pair(a,b)
            assert actual == previous, 'worker verifier result changed'
        if job['cards'][0]['phase'] != 'cold_prefix': reports.append(diagnose(b))
    return job,reports


def prerequisites(root, inputs):
    from artifacts import find_inputs
    spec, job = read(root/'campaign.json'), read(root/'job.json')
    gates = read(root/'recovery_gates.json')
    assert set(gates) == {str(n) for n in job['requires']}
    receipts = {}
    for path in find_inputs(inputs,'phase1_receipt.json'):
        item = read(path)
        if item.get('campaign_id') == spec['campaign_id']:
            assert item['job'] not in receipts, 'duplicate prerequisite job'
            receipts[item['job']] = path
    assert set(job['requires']) <= set(receipts), '前段の合格OutputをすべてInputへ追加してください'
    total = 0; reports = []; proofs = {}
    for n in job['requires']:
        path = receipts[n]; previous_root = path.parent
        oldjob, data = check_job(previous_root,spec,True)
        receipt = read(path)
        gate = gates[str(n)]
        assert gate['status'] == 'job_complete_api_and_files_verified'
        assert gate['receipt_sha256'] == sha(path) and gate['campaign_id'] == spec['campaign_id']
        assert gate['phase1_started_utc']==receipt['phase1_started_utc']==read(root/'summary.json')['phase1_started_utc']
        assert receipt['status'] == 'worker_verified_pending_recovery' and receipt['job'] == n
        assert receipt['inventory_sha256'] == sha(previous_root/'evidence_inventory.json')
        assert receipt['verified_pairs'] == len(oldjob['cards'])//2
        assert sha(previous_root/'campaign.json') == receipt['campaign_sha256']
        total += sum(p.stat().st_size for p in previous_root.rglob('*') if p.is_file())
        reports += data; proofs[str(n)] = sha(path)
    assert total < 2*1024**3, 'campaign cumulative output budget exceeded'
    save(root/'prerequisites_checked.json',dict(status='passed',required_jobs=job['requires'],receipts_sha256=proofs,
        previous_output_bytes=total,campaign_id=spec['campaign_id'],verification_python=list(sys.version_info[:3])))
    # 全中立性を揃えてから支持を見る。ここでは候補動作/性能試験を起動しない。
    return reports


def complete(root):
    spec = read(root/'campaign.json'); job, reports = check_job(root,spec,True)
    prior = read(root/'prerequisites_checked.json')
    assert prior['status'] == 'passed' and prior['required_jobs'] == job['requires']
    current_bytes = sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
    assert current_bytes+prior['previous_output_bytes'] < 2*1024**3
    if reports: save(root/'diagnosis.json',dict(matches=reports,performance_samples_added=0))
    if job['job'] == len(spec['jobs']):
        all_reports = prerequisites(root,Path('/kaggle/input'))+reports
        # 固定20完走=10通常/記録対。coldは支持件数に加えない。
        assert len(all_reports) == 10
        save(root/'mechanical_support.json',select_branch(all_reports))
    inventory = {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts
                 and p.name not in ('summary.json','phase1_receipt.json','evidence_inventory.json','complete.log')}
    save(root/'evidence_inventory.json',inventory)
    assert sum(p.stat().st_size for p in root.rglob('*') if p.is_file())+prior['previous_output_bytes']+16384 < 2*1024**3
    save(root/'phase1_receipt.json',dict(status='worker_verified_pending_recovery',campaign_id=spec['campaign_id'],
        phase1_started_utc=read(root/'summary.json')['phase1_started_utc'],
        job=job['job'],verified_pairs=len(job['cards'])//2,planned_cards=len(job['cards']),
        verified_cold_prefix=len(job['cards']) if job['cards'][0]['phase']=='cold_prefix' else 0,
        verified_full_matches=0 if job['cards'][0]['phase']=='cold_prefix' else len(job['cards']),
        performance_samples_added=0,candidate_selected=False,
        campaign_sha256=sha(root/'campaign.json'),inventory_sha256=sha(root/'evidence_inventory.json'),
        verification_python=list(sys.version_info[:3]),verification_executable=sys.executable))


def recover(root, spec):
    job,_ = check_job(root,spec,False)
    receipt = read(root/'phase1_receipt.json'); state = read(root/'summary.json')
    assert state['status'] == 'job_complete_pending_recovery'
    assert receipt['inventory_sha256'] == sha(root/'evidence_inventory.json')
    assert receipt['campaign_sha256'] == sha(root/'campaign.json')
    assert state['receipt_sha256'] == sha(root/'phase1_receipt.json')
    assert receipt['job'] == job['job'] and receipt['verified_pairs'] == len(job['cards'])//2
    return dict(status='recovered_files_match_worker_evidence',job=job['job'],worker_receipt=receipt,
        phase1_started_utc=receipt['phase1_started_utc'],
        local_native_execution=False,api_version_and_saved_notebook_checks='separately_required',
        note='同Python3.10のworker検査原本と全SHAを再照合。Kaggle実版/コード/CPU/offline/Input版はAPI原本で別途確認する。')


if __name__ == '__main__':
    mode, root = sys.argv[1],Path(sys.argv[2])
    if mode == 'recover':
        spec = read(Path(__file__).parent/'campaign.json')
        save(Path(sys.argv[3]),recover(root,spec))
    else:
        assert sys.version_info[:2] == (3,10)
        if mode == 'prerequisites': prerequisites(root,Path(sys.argv[3]))
        elif mode == 'complete': complete(root)
        else: raise ValueError(mode)
