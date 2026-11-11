"""One prelocked candidate; paired Red/Blue seed means; no phase/old-version pooling."""
import math,statistics
from common import HERE,read,sha,save,stamp
from comparison_student import student_upper

def estimate(values):
    assert len(values)>=2 and all(math.isfinite(x) for x in values)
    mean=statistics.mean(values);se=statistics.stdev(values)/math.sqrt(len(values))
    # Zero-variance samples do not establish an uncertainty estimate for adoption.
    return dict(n=len(values),mean=mean,se=se,p=student_upper(mean/se,len(values)-1) if se>0 else 1.)

def evaluate(rows,phase):
    assert phase in ('exploration','confirmation')
    expected={c['card_id']:c for j in read(HERE/'comparison_plan.json')['jobs'] if j['phase']==phase for c in j['cards']}
    n=20 if phase=='exploration' else 45
    assert len(expected)==n*8 and len(rows)==len(expected)
    scores={};seen=set()
    for r in rows:
        assert r['card_id'] in expected and r['card_id'] not in seen;card=expected[r['card_id']]
        assert all(r[k]==v for k,v in card.items())
        assert r['verified'] is True and r['error'] is None and r['score_contract']=='official_v120_raw_S_no_clipping'
        assert type(r['score']) in (float,int) and math.isfinite(r['score'])
        pin=r['raw_result_sha256'];assert len(pin)==64 and all(x in '0123456789abcdef' for x in pin)
        key=(r['seed'],r['opponent'],r['color'],r['variant']);assert key not in scores
        scores[key]=r['score'];seen.add(r['card_id'])
    seeds=sorted({c['seed'] for c in expected.values()});assert len(seeds)==n
    contrasts={};colors={}
    for op in ('B26','A25'):
        contrasts[op]=estimate([statistics.mean(scores[s,op,c,'SwitchResidual']-scores[s,op,c,'R0'] for c in ('Red','Blue')) for s in seeds])
        for color in ('Red','Blue'):
            x=estimate([scores[s,op,color,'SwitchResidual']-scores[s,op,color,'R0'] for s in seeds])
            colors[op+'/'+color]=dict(x,negative_2SE=x['mean']<0 and x['mean']<=-2*x['se'])
    passed=all(x['mean']>0 and x['se']>0 and x['mean']>=2*x['se'] and x['p']<=.025 for x in contrasts.values()) and not any(x['negative_2SE'] for x in colors.values())
    return dict(status='evaluated_fixed_complete_phase',phase=phase,at=stamp(),passed=passed,seed_units=n,rows=len(rows),
                contrasts=contrasts,color_safety=colors,candidate_sha256=read(HERE/'candidate_binding.json')['zip_sha256'],
                protocol_sha256=sha(HERE/'protocol.json'),phases_not_pooled=True)

def reforecast(reports):
    jobs=read(HERE/'comparison_plan.json')['jobs'];budget=read(HERE/'budget.json')
    resource=[j for j in jobs if j['phase']=='resource'];assert len(reports)==len(resource) and sum(r['verified_matches'] for r in reports)==20
    observations={};fixed_bytes=[];setup=[];queue=[]
    for report in reports:
        times={r['card_id']:r for r in report['times']};sizes={r['card_id']:r for r in report['sizes']}
        for row in report['verified_rows']:
            key=(row['opponent'],row['color'],row['variant']);assert key not in observations
            observations[key]=dict(times[row['card_id']],**sizes[row['card_id']])
        fixed_bytes.append(report['fixed_all_host_API_bytes'])
        setup.append(max(0,report['notebook_wall_seconds']-sum(r['all_case_seconds'] for r in report['times'])))
        queue.append(max(0,report['full_POST_to_host_audit_seconds']-report['notebook_wall_seconds']))
    assert len(observations)==20
    f=1.5;future_bytes={};future_seconds={};job_proofs=[];fits=True
    for phase in ('exploration','confirmation'):
        selected=[j for j in jobs if j['phase']==phase];durations=[];future_bytes[phase]=0
        for job in selected:
            predicted=[observations[c['opponent'],c['color'],c['variant']] for c in job['cards']]
            size=math.ceil(f*max(fixed_bytes))+sum(math.ceil(f*x['case_bytes']) for x in predicted)
            duration=f*(max(setup)+max(queue)+sum(x['all_case_seconds'] for x in predicted))
            fits &= size<=job['all_raw_cap_bytes'] and duration<=job['session_seconds']
            fits &= all(f*x['case_bytes']<=4*1024**2 and f*x['official_process_seconds']<=1800 for x in predicted)
            fits &= f*(max(setup)+sum(x['all_case_seconds']-x['official_process_seconds'] for x in predicted))<=1800
            future_bytes[phase]+=size;durations.append((job,duration));job_proofs.append(dict(job_id=job['id'],bytes=size,seconds=duration))
        # First full block gate, then three lanes; no optimistic overlap with confirmation.
        first=durations[0][1];lanes=[first]*3
        for _,d in durations[1:]:i=min(range(3),key=lanes.__getitem__);lanes[i]+=d
        future_seconds[phase]=max(lanes)
    from datetime import datetime,timezone
    remaining=(datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])-datetime.now(timezone.utc)).total_seconds()
    future=sum(future_seconds.values())+5*3600+12*3600+2*3600+160*60
    gates=dict(all20_complete=True,case_job_nonmatch_caps=bool(fits),fixed_host_API_one_MiB=f*max(fixed_bytes)<=1024**2,
               retention=future_bytes['exploration']<=budget['new_components_bytes']['exploration_160'] and future_bytes['confirmation']<=budget['new_components_bytes']['confirmation_360'],
               absolute_deadline_with_retry_ZIP_queue_reserve=future<=remaining,
               exploration48h=future_seconds['exploration']<=48*3600,confirmation104h=future_seconds['confirmation']<=104*3600)
    result=dict(status='passed' if all(gates.values()) else 'failed',performance_launch_ready=all(gates.values()),at=stamp(),factor=f,gates=gates,
                predicted_bytes=future_bytes,predicted_wall_seconds=future_seconds,total_future_reserved_seconds=future,remaining_seconds=remaining,
                setup_max_seconds=max(setup),external_queue_recovery_max_seconds=max(queue),jobs=job_proofs,scores_not_used=True,
                resource_single_seed_per_condition_uncertainty=True)
    save(HERE/'comparison_reforecast.json',result);return result
