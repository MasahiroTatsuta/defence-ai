"""Phase1全原票→最初1対回収→残6戦の依存をworkerと回収側の両方で検査。"""
from pathlib import Path
import sys

from binding import input_roots, safe, select_events
from behavior_check import verify_behavior
from evidence import read, save, sha

EXCLUDED = ('summary.json','phase2_receipt.json','evidence_inventory.json','complete.log')


def inventories(root,spec):
    assert read(root/'campaign.json') == spec
    assert read(root/'binding.json') == spec['binding'] and sha(root/'binding.json') == spec['binding_sha256']
    for name,expected in spec['helpers_sha256'].items(): assert sha(safe(root,'helpers/'+name)) == expected
    for name,expected in spec['binding']['candidate_source_sha256'].items(): assert sha(safe(root,'helpers/'+name)) == expected
    assert read(root/'environment.json') == spec['bundle_environment']
    assert sha(root/'submission'/spec['l50_zip_name']) == spec['l50_zip_sha256']
    if (root/'evidence_inventory.json').exists():
        inventory = read(root/'evidence_inventory.json')
        actual = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()
                  and '__pycache__' not in p.parts and p.name not in EXCLUDED}
        assert set(inventory) == actual, 'missing/extra worker output'
        for name,expected in inventory.items(): assert sha(safe(root,name)) == expected


def check_job(root,spec,rerun,phase1=None):
    root = Path(root); inventories(root,spec)
    job = read(root/'job.json'); assert job == spec['jobs'][job['job']-1]
    expected = {c['phase']+'_'+c['pair_id']+'_'+c['variant'] for c in job['cards']}
    assert {p.name for p in (root/'matches').iterdir() if p.is_dir()} == expected
    state = read(root/'summary.json')
    assert state['status'] in ('pairs_complete','job_complete_pending_recovery') and state['active_match'] is None
    assert state['completed_pairs'] == [f'pair_{i+1}.json' for i in range(len(job['cards'])//2)]
    reports = []
    for index in range(0,len(job['cards']),2):
        cards = job['cards'][index:index+2]
        pair = [root/'matches'/(c['phase']+'_'+c['pair_id']+'_'+c['variant']) for c in cards]
        for dest,card in zip(pair,cards): assert read(dest/'card.json') == read(dest/'metrics.json')['card'] == card
        report = read(root/f'pair_{index//2+1}.json')
        assert report['status'] == 'passed' and report['native_execution_verified'] and report['targets_history_commands_checked']
        assert report['verification_python'][:2] == [3,10]
        assert report['exact_until_first_intervention'] and report['float_tolerance'] == 0
        for name,expected_hash in report['evidence_sha256'].items(): assert sha(safe(root/'matches',name)) == expected_hash
        if rerun: assert verify_behavior(*pair,phase1=phase1) == report, 'worker behavior verifier changed'
        reports.append(report)
    return job,reports


def prerequisites(root,inputs):
    from artifacts import find_inputs
    spec,job = read(root/'campaign.json'),read(root/'job.json')
    binding = spec['binding']
    phase1 = input_roots(inputs,binding['phase1_proofs'])
    assert select_events(phase1) == binding['primary_events'], 'binding no longer matches mechanical selection'
    gates = read(root/'recovery_gates.json')
    assert set(gates) == {str(n) for n in job['requires']}
    previous = {}
    for path in find_inputs(inputs,'phase2_receipt.json'):
        receipt = read(path)
        if receipt.get('campaign_id') == spec['campaign_id']:
            assert receipt['job'] not in previous, 'duplicate predecessor'
            previous[receipt['job']] = path
    reports = []; prior_bytes = 0; receipts = {}
    for n in job['requires']:
        path = previous[n]; gate = gates[str(n)]; oldroot = path.parent
        receipt = read(path)
        assert gate['status'] == 'job_complete_api_and_files_verified' and gate['campaign_id'] == spec['campaign_id']
        assert gate['receipt_sha256'] == sha(path)
        assert receipt['inventory_sha256'] == sha(oldroot/'evidence_inventory.json')
        assert receipt['campaign_sha256'] == sha(oldroot/'campaign.json')
        assert gate['phase2_started_utc'] == receipt['phase2_started_utc'] == read(root/'summary.json')['phase2_started_utc']
        assert receipt['status'] == 'worker_verified_pending_recovery' and receipt['job'] == n
        oldjob,data = check_job(oldroot,spec,True,phase1)
        assert receipt['verified_full_matches'] == len(oldjob['cards'])
        reports += data; receipts[str(n)] = sha(path)
        prior_bytes += sum(p.stat().st_size for p in oldroot.rglob('*') if p.is_file())
    assert prior_bytes < 2*1024**3
    save(root/'prerequisites_checked.json',dict(status='passed',phase1_all_raw_verified=True,
        phase1_cold=12,phase1_full=20,binding_mechanical_selection_verified=True,
        required_jobs=job['requires'],receipts_sha256=receipts,previous_output_bytes=prior_bytes,
        campaign_id=spec['campaign_id'],verification_python=list(sys.version_info[:3])))
    return phase1,reports


def complete(root):
    spec = read(root/'campaign.json')
    phase1,prior_reports = prerequisites(root,Path('/kaggle/input'))
    job,reports = check_job(root,spec,True,phase1)
    prior = read(root/'prerequisites_checked.json')
    current_bytes = sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
    assert current_bytes+prior['previous_output_bytes']+32768 < 2*1024**3
    if job['job'] == len(spec['jobs']):
        all_reports = prior_reports+reports
        assert len(all_reports) == 4 and sum(r['live_changes'] for r in all_reports) > 0, '8戦が全て無介入。再抽選せず停止'
        save(root/'phase2_behavior.json',dict(status='behavior_verified_pending_api_recovery',verified_full_matches=8,
            live_changes=sum(r['live_changes'] for r in all_reports),performance_samples_added=0,
            candidate_selected=False,exploration_started=False,source_binding_sha256=spec['binding_sha256']))
    inventory = {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()
                 and '__pycache__' not in p.parts and p.name not in EXCLUDED}
    save(root/'evidence_inventory.json',inventory)
    save(root/'phase2_receipt.json',dict(status='worker_verified_pending_recovery',campaign_id=spec['campaign_id'],
        phase2_started_utc=read(root/'summary.json')['phase2_started_utc'],job=job['job'],
        verified_full_matches=len(job['cards']),verified_pairs=len(reports),live_changes=sum(r['live_changes'] for r in reports),
        performance_samples_added=0,candidate_selected=False,campaign_sha256=sha(root/'campaign.json'),
        inventory_sha256=sha(root/'evidence_inventory.json'),binding_sha256=sha(root/'binding.json'),
        verification_python=list(sys.version_info[:3]),verification_executable=sys.executable))


def recover(root,spec):
    job,_ = check_job(root,spec,False)
    receipt,state = read(root/'phase2_receipt.json'),read(root/'summary.json')
    assert state['status'] == 'job_complete_pending_recovery'
    assert receipt['status'] == 'worker_verified_pending_recovery'
    assert receipt['job'] == job['job'] and receipt['verified_full_matches'] == len(job['cards'])
    assert receipt['verified_pairs'] == len(job['cards'])//2
    assert receipt['inventory_sha256'] == sha(root/'evidence_inventory.json')
    assert receipt['campaign_sha256'] == sha(root/'campaign.json') and receipt['binding_sha256'] == spec['binding_sha256']
    assert receipt['verification_python'][:2] == [3,10]
    assert state['receipt_sha256'] == sha(root/'phase2_receipt.json')
    if job['job'] == 2:
        behavior = read(root/'phase2_behavior.json')
        assert behavior['status'] == 'behavior_verified_pending_api_recovery' and behavior['verified_full_matches'] == 8
        assert behavior['live_changes'] > 0 and behavior['exploration_started'] is False
    return dict(status='recovered_files_match_worker_evidence',job=job['job'],worker_receipt=receipt,
        phase2_started_utc=receipt['phase2_started_utc'],local_native_execution=False,
        api_version_and_saved_notebook_checks='separately_required',performance_samples_added=0)


if __name__ == '__main__':
    mode,root = sys.argv[1],Path(sys.argv[2])
    if mode == 'recover': save(Path(sys.argv[3]),recover(root,read(Path(__file__).parent/'campaign.json')))
    else:
        assert sys.version_info[:2] == (3,10)
        if mode == 'prerequisites': prerequisites(root,Path(sys.argv[3]))
        elif mode == 'complete': complete(root)
        else: raise ValueError(mode)
