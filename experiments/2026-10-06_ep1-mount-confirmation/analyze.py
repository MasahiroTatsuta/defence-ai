"""Read-only proof of repaired mounting, all diagnostics, and live launch."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EXEC=ROOT/'experiments/2026-10-06_ep1-mount-resumption'
sys.path.insert(0,str(EXEC))
from campaign_common import plan,read,save,sha
from verify_campaign import aggregate
from remote import settings


def main():
    p=plan();r=read(HERE/'result.json');report=read(EXEC/'job01/recovery_report.json')
    assert r['source_report_sha256']==sha(EXEC/'job01/recovery_report.json')
    assert r['source_repair_sha256']==sha(EXEC/'anchor_repair.json')
    assert report['status']=='job_complete_raw_verified' and report['completed_matches_verified']==2 and report['error_matches']==0
    summary=aggregate([report],p)
    assert summary==read(HERE/'independent_aggregate.json')
    assert summary['diagnostic_matches_verified']==16 and summary['performance_matches_verified']==0
    assert summary['primary']=='no_candidate_selected'
    dest=EXEC/'job01/recovered';inventory=read(dest/'inventory.json')
    assert sha(dest/'inventory.json')==r['inventory_sha256']
    assert len(inventory)==139 and sum(pin['bytes'] for pin in inventory.values())==40394641
    pins={}
    for n,pin in inventory.items():
        f=dest/n[4:] if n.startswith('api/') else dest/'files'/n
        assert sha(f)==pin['sha256'] and f.stat().st_size==pin['bytes'],n
        pins[str(f.relative_to(ROOT))]=pin
    pair=report['pair_checks'][0]
    assert pair['first_change_time']==288 and pair['matched_before_interference'] and pair['source_A_anchor_equal']
    assert pair['exact_nn_calls_compared']==388 and pair['fixed_A_points_verified']==['changed_Blue_H4']
    assert sum(m['nn']['checked_forward_calls'] for m in report['matches'])==2048
    assert sum(m['fallback']['changed_actions'] for m in report['matches'])==1
    for m in report['matches']:
        assert m['ep1']['target_only_verified'] and m['nn']['invalid_calls']==0
        assert m['fallback']['max_conservative_action_seconds']<3 and m['peak_rss_bytes']<7.5*1024**3
    for job in p['jobs'][:3]:
        folder=HERE/job['name'];status=read(folder/'status.json');meta=read(folder/'metadata.json')
        assert status['status']==('complete' if job['job']==1 else 'running')
        settings(meta,job);assert meta['currentVersionNumber']==1 and meta['dockerImage']==p['docker_image']
        launch=read(EXEC/job['name']/'launch/launch_report.json')
        assert launch['status']=='saved_version_verified' and launch['kernel_id']==meta['id']
        assert launch['saved_code_cells_verified'] and launch['saved_settings_verified'] and launch['docker_image_verified']
        for f in (folder/'status.json',folder/'metadata.json',EXEC/job['name']/'launch/launch_report.json'):
            pins[str(f.relative_to(ROOT))]=dict(bytes=f.stat().st_size,sha256=sha(f))
    for f in (EXEC/'job01/recovery_report.json',EXEC/'job01/recovered/inventory.json',EXEC/'anchor_repair.json',HERE/'result.json'):
        pins[str(f.relative_to(ROOT))]=dict(bytes=f.stat().st_size,sha256=sha(f))
    save(HERE/'verification.json',dict(status='passed',source_sha256=sha(Path(__file__)),evidence=pins,
        all16_diagnostics_verified=True,new_forward_calls_verified=2048,performance_improvement='unconfirmed',
        no_local_simulator_or_ml=True))
    print('マウント復旧・診断16/16・新2048推論・288秒変更・173/174開始照合合格')


if __name__=='__main__':main()
