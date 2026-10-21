"""363失敗後の記録割当だけを再配分。カード・既存試行・固定研究期限は保持。"""
import copy
from common import HERE, read, save, sha, stamp
from gates import resource_reservation

INCIDENT = HERE/'incidents/363-log-lease'
OUTPUT_FLOOR = 64*1024**2
API_BYTES = 1024**2


def revised(spec, state):
    result = copy.deepcopy(spec)
    changed = []
    for job in result['jobs']:
        if job['id'] not in result['authorized_job_ids'] or state['jobs'][job['id']].get('accepted_attempt'):
            continue
        old = dict(output_lease_bytes=job['output_lease_bytes'], all_raw_lease_bytes=job['all_raw_lease_bytes'])
        job['output_lease_bytes'] = max(job['output_lease_bytes'], OUTPUT_FLOOR)
        job['all_raw_lease_bytes'] = job['output_lease_bytes'] + API_BYTES
        changed.append(dict(job_id=job['id'], before=old,
                            after={key:job[key] for key in old}))
    reserve = resource_reservation(result, state['jobs'])
    assert reserve['fits'], 'whole-study five GiB reservation exceeded'
    result['logging_reallocation'] = dict(incident='incidents/363-log-lease/failure_audit.json',
        incident_sha256=sha(INCIDENT/'failure_audit.json'), output_floor_bytes=OUTPUT_FLOOR,
        job_ids=[entry['job_id'] for entry in changed])
    return result, changed, reserve


def main():
    # One explicit revision from preserved evidence; never regenerate the consumed design.
    assert not (HERE/'logging_reallocation.json').exists(), 'revision already applied'
    original=read(INCIDENT/'campaign.json');state=read(HERE/'state.json')
    assert read(HERE/'campaign.json') == original
    spec,changes,reserve=revised(original,state)
    report=dict(status='logging_only_reallocation_reserved',at_utc=stamp(),changes=changes,
        original_campaign_sha256=sha(INCIDENT/'campaign.json'),reservation=reserve,
        fixed_deadline_utc=spec['fixed_stage_deadlines']['confirmation'],
        existing_attempt_specs_unchanged=True,partial_failed_samples_added=0,
        meaning='64MiB output floor for unaccepted jobs only; failed/running originals retained; no native/science/official limit changes')
    save(HERE/'logging_reallocation.json',report)
    budget=read(HERE/'budget_review.json')
    budget.update(status='remaining_reserved_after_363_logging_reallocation',reservation=reserve,
        logging_reallocation_sha256=sha(HERE/'logging_reallocation.json'))
    save(HERE/'budget_review.json',budget);save(HERE/'campaign.json',spec)
    manifest=read(HERE/'build_manifest.json')
    manifest.update(campaign_sha256=sha(HERE/'campaign.json'),budget_review_sha256=sha(HERE/'budget_review.json'),
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')})
    save(HERE/'build_manifest.json',manifest)
    print('logging only; changed jobs',len(changes),'reserved bytes',reserve['total_reserved_bytes'])


if __name__=='__main__':main()
