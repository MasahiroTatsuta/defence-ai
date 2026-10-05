"""Final GET-only verification, reuse byte-identical prior checks, recompute statistics."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, localcontext
from pathlib import Path
import csv
import json
import os
import socket
import sys
import certifi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAMPAIGN = ROOT / 'experiments/2026-10-05_tf2-feedback-channel-retry'
PRIOR = ROOT / 'experiments/2026-10-05_tf2f-progress-recovery'
sys.path.insert(0, str(CAMPAIGN))
from campaign_common import plan, read, save, sha, code_hashes
from remote import API, OWNER, get, token, query, settings, stamp, source, image, verify_archive
from verify_campaign import verify_job, aggregate, check_result


def observe(job, tok):
    pulled = get(API + '/kernels/pull?' + query(job['slug']), tok)
    status = get(API + '/kernels/status?' + query(job['slug']), tok)
    launch = read(CAMPAIGN / job['name'] / 'launch/launch_report.json')
    meta = pulled['metadata']
    settings(meta, job)
    assert meta['id'] == launch['kernel_id'] and meta['currentVersionNumber'] == job['version'] == 1
    assert meta['dockerImage'] == image() and status['status'] == 'complete'
    assert code_hashes(json.loads(pulled['blob']['source'])) == code_hashes(read(source(job)))
    dest = HERE / 'live_api' / job['name']
    save(dest / 'metadata.json', meta)
    save(dest / 'status.json', status)
    (dest / 'notebook.ipynb').write_text(pulled['blob']['source'])
    return dict(job=job['job'], kernel=OWNER+'/'+job['slug'], kernel_id=meta['id'], version=1,
        status='complete', observed_at=stamp(), code_and_settings_verified=True,
        files_sha256={n: sha(dest/n) for n in ('metadata.json','status.json','notebook.ipynb')})


def independent_statistics(rows, p, expected):
    groups, flags, seed_rows = {}, [], []
    with localcontext() as ctx:
        ctx.prec = 50
        for opponent in ('H4', 'BenchMark'):
            for color in (None, 'Red', 'Blue'):
                differences, am, bm = [], [], []
                for seed in p['performance_seeds']:
                    scores = {}
                    for mode in ('A', 'TF2F'):
                        subset = [m for m in rows if m['seed']==seed and m['opponent']==opponent
                                  and m['variant']==mode and (color is None or m['color']==color)]
                        assert len(subset) == (2 if color is None else 1)
                        scores[mode] = sum(Decimal(str(m['score'])) for m in subset) / len(subset)
                    diff = scores['TF2F']-scores['A']
                    differences.append(diff); am.append(scores['A']); bm.append(scores['TF2F'])
                    seed_rows.append(dict(opponent=opponent,color=color or 'RedBlue',seed=seed,
                        A_mean=str(scores['A']),TF2F_mean=str(scores['TF2F']),difference=str(diff)))
                n = Decimal(len(differences))
                mean = sum(differences)/n
                se = (sum((d-mean)**2 for d in differences)/(n*(n-1))).sqrt()
                key = opponent + '/' + (color or 'RedBlue')
                groups[key] = dict(A_mean=float(sum(am)/n),TF2F_mean=float(sum(bm)/n),
                    paired_difference=float(mean),paired_se=float(se),difference_in_se=float(mean/se) if se else None)
                if color is None:
                    for k,v in groups[key].items(): assert abs(v-expected['statistics'][opponent][k]) < 1e-12, k
                if mean < 0 and mean <= -2*se: flags.append(dict(opponent=opponent,color=color))
        assert flags == [dict(opponent=f['opponent'],color=f['color']) for f in expected['negative2SE_flags']]
    save(HERE/'independent_statistics.json',dict(method='Decimal precision50; SE=sqrt(sum((d-mean)^2)/(n*(n-1))); n20 seeds; red/blue averaged first',
        groups=groups,negative2SE_flags=flags,all_statistics_equal_to_campaign_within=1e-12))
    with (HERE/'seed_differences.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(seed_rows[0]));writer.writeheader();writer.writerows(seed_rows)


def main():
    os.environ['SSL_CERT_FILE'] = certifi.where();socket.setdefaulttimeout(30)
    started = stamp();p=plan();tok=token()
    state=read(CAMPAIGN/'controller_state.json')
    assert state['status']=='complete' and state['completed_jobs']==list(range(1,24))
    assert not state['active_jobs'] and not state['pending_jobs'] and not state['failed_jobs']
    save(HERE/'controller_snapshot.json',state)
    with ThreadPoolExecutor(max_workers=4) as pool:
        observations=list(pool.map(lambda j: observe(j,tok),p['jobs']))
    inputs=[]
    for slug,version in [('defence-ai4',2),('defence-ai11',1),('defence-ai64',1),('defence-ai65',1),('defence-ai66',1)]:
        meta=get(API+'/kernels/pull?'+query(slug),tok)['metadata'];status=get(API+'/kernels/status?'+query(slug),tok)
        assert meta['currentVersionNumber']==version and status['status']=='complete'
        save(HERE/'live_api'/slug/'metadata.json',meta);save(HERE/'live_api'/slug/'status.json',status)
        inputs.append(dict(kernel=OWNER+'/'+slug,version=version,status='complete'))
    save(HERE/'live_api_verification.json',dict(observed_at=stamp(),jobs=observations,inputs=inputs,manual_post_count=0,certificate_verification=True))
    prior=read(PRIOR/'final_verification.json');reports=[];inventories=[];new=[];reused=[]
    assert prior['campaign_id']==p['campaign_id']
    for job in p['jobs']:
        if job['job'] in prior['recovered_jobs']:
            f=PRIOR/'verified_jobs'/(job['name']+'.json')
            assert sha(f)==prior['reports_sha256'][str(job['job'])]
            report=read(f);run=verify_archive(job)
            assert report['inventory_sha256']==sha(CAMPAIGN/job['name']/'recovered/inventory.json')
            reused.append(job['job'])
            print('前回原票の全SHA不変:',job['name'],flush=True)
        else:
            report=verify_job(job);run=verify_archive(job);new.append(job['job'])
            print('追加原票再検査合格:',job['name'],report['completed_matches_verified'],flush=True)
        assert report==read(CAMPAIGN/job['name']/'recovery_report.json')
        for m in report['matches']:
            raw=check_result(run/m['directory'],m['color'])
            assert all(m[k]==v for k,v in raw.items())
        save(HERE/'verified_jobs'/(job['name']+'.json'),report);reports.append(report)
        inv=read(CAMPAIGN/job['name']/'recovered/inventory.json')
        inventories.append(dict(job=job['job'],files=len(inv),bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=report['inventory_sha256']))
    rows=[m for r in reports for m in r['matches']]
    ids=[(m['phase'],m['seed'],m['color'],m['opponent'],m['variant']) for m in rows]
    assert len(ids)==len(set(ids))==172
    ag=aggregate(reports,p);assert ag==read(CAMPAIGN/'aggregate.json')
    perf=[m for m in rows if m['phase']==2]
    independent_statistics(perf,p,ag)
    counts={}
    for opponent in ('H4','BenchMark'):
        for variant in ('A','TF2F'):
            group=[m for m in perf if m['opponent']==opponent and m['variant']==variant]
            counts[opponent+'/'+variant]={outcome:sum(m['outcome']==outcome for m in group) for outcome in sorted({m['outcome'] for m in group})}
    result=dict(status='all172_verified_no_candidate_selected',started_at=started,finished_at=stamp(),campaign_id=p['campaign_id'],
        total_matches_verified=172,newly_verified_matches=sum(r['completed_matches_verified'] for r in reports if r['job'] in new),
        prior_verified_matches_reused=sum(r['completed_matches_verified'] for r in reports if r['job'] in reused),
        prior_verification_sha256=sha(PRIOR/'final_verification.json'),newly_verified_jobs=new,byte_identical_prior_jobs=reused,
        diagnostic_pairs_verified=6,saved_states_verified=9,performance_pairs_verified=80,error_matches=0,
        raw_files=sum(i['files'] for i in inventories),raw_bytes=sum(i['bytes'] for i in inventories),inventories=inventories,
        max_conservative_action_seconds=max(m['channel']['max_conservative_action_seconds'] for m in rows),
        max_rss_gib=max(m['peak_rss_bytes'] for m in rows)/1024**3,max_match_wall_seconds=max(m['elapsed_seconds'] for m in rows),
        nn_forward_calls_verified=sum(m['channel']['all_nn_calls_mask_and_hidden_verified'] for m in rows),
        counts=counts,aggregate=ag,independent_statistics_sha256=sha(HERE/'independent_statistics.json'),
        reports_sha256={r['job']:sha(HERE/'verified_jobs'/('job%02d.json'%r['job'])) for r in reports},
        live_api_sha256=sha(HERE/'live_api_verification.json'),manual_post_count=0,automatic_adoption=False)
    save(HERE/'verification.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('inventories','reports_sha256')},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
