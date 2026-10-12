"""新版初回診断の回収原本をstdlibで独立照合。pickle/torch/nativeをロードしない。"""
from common import *
from check_profiles import check


def verify_inventory(archive):
    inventory = read(archive / 'inventory.json')
    expected = {'files/' + item['fileName'] for item in read(archive / 'output-index.json')}
    assert set(inventory) == expected | {'api/' + name for name in API_RECORDS}
    for name, record in inventory.items():
        path = archive / (name[4:] if name.startswith('api/') else name)
        assert path.stat().st_size == record['bytes'] and sha(path) == record['sha256'], name
    return inventory


def verify_job(job):
    campaign = plan()
    dest = directory(job)
    archive = dest / 'recovered'
    inventory = verify_inventory(archive)
    metadata = read(archive / 'metadata.json')
    assert read(archive / 'status.json')['status'] == 'complete'
    from remote import settings
    settings(metadata, job)
    assert metadata['id'] == read(dest / 'launch/accepted.json')['kernel_id']
    assert code_hashes(read(archive / 'notebook.ipynb')) == code_hashes(read(ROOT / job['notebook']))
    run, = (archive / 'files').glob(job['run_prefix'] + '*')
    summary = read(run / 'summary.json')
    assert summary['status'] == 'diagnostics_complete_pending_recovery'
    assert read(run / 'campaign.json') == campaign and read(run / 'job.json') == job
    assert read(run / 'environment.json') == campaign['bundle_environment']
    assert read(run / 'distribution_manifest.json') == campaign['distribution']
    assert sha(run / 'input_bundle_manifest.json') == campaign['bundle_manifest_sha256']
    assert sha(run / 'output_sha256.json') == summary['output_sha256_manifest']
    output_hashes = read(run / 'output_sha256.json')
    actual = {str(p.relative_to(run)) for p in run.rglob('*') if p.is_file()
              and '__pycache__' not in p.parts and p.name not in ('summary.json', 'output_sha256.json')}
    assert actual == set(output_hashes)
    for name, digest in output_hashes.items():
        assert sha(run / name) == digest, name
    for name, digest in campaign['helpers_sha256'].items():
        assert sha(run / 'helpers' / name) == digest, name
    for name, digest in campaign['bundle_files'].items():
        if name.startswith('payload/'):
            assert sha(run / name) == digest, name
    for name, digest in campaign['agent_files'].items():
        assert sha(run / 'payload/eval/SubmissionAgent' / name) == digest, name
    checked = check(run)
    assert checked == read(run / 'profiles_check.json')
    return dict(status='diagnostic_outputs_verified', checks=checked,
                archived_files=len(inventory), archived_bytes=sum(row['bytes'] for row in inventory.values()),
                inventory_sha256=sha(archive / 'inventory.json'), performance_samples_added=0,
                candidate_selected=False, auto_adopt=False, local_native_execution=False)
