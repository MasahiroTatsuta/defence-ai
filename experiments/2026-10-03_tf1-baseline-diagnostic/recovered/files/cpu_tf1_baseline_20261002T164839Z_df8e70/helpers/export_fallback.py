"""CSV exports from checked TF1 sidecars only."""
import csv
import gzip
import json
from pathlib import Path


def export(dest, context):
    dest = Path(dest)
    fields = ('case','seed','color','opponent','variant','time_s','asset','raw_target',
        'effective_target','changed','trigger','chosen_target','eligible_targets',
        'excluded_engaged_targets','observed_missiles_json','effective_gates_json','adapter_seconds')
    targets = ('time_s','asset','index','target_truth','r_norm','all_pass','own_live_target',
        'gates_json','elapsed_since_shot','shot_threshold','shot_interval')
    with (dest/'fallback_decisions.csv').open('w',newline='',encoding='utf-8-sig') as df, \
            (dest/'fallback_targets.csv').open('w',newline='',encoding='utf-8-sig') as tf:
        dw = csv.DictWriter(df,fieldnames=fields,lineterminator='\n')
        tw = csv.DictWriter(tf,fieldnames=targets,lineterminator='\n')
        dw.writeheader(); tw.writeheader()
        with gzip.open(dest/'fallback.jsonl.gz','rt') as stream:
            for line in stream:
                r = json.loads(line)
                d = dict({k:context.get(k,'') for k in ('case','seed','color','opponent','variant')},
                    time_s=r['time'],asset=r['asset'],raw_target=r['raw_nn_action'][0]['target'],
                    effective_target=r['effective_deploy_action'][0]['target'],changed=r['changed'],
                    observed_missiles_json=json.dumps(r['own_observed_missiles'],ensure_ascii=False),
                    effective_gates_json=json.dumps(r['effective_gates'],ensure_ascii=False),
                    adapter_seconds=r['adapter_seconds'], **r['decision'])
                dw.writerow(d)
                engaged = {m['target']['truth'] for m in r['own_observed_missiles']}
                for c in r['candidates']:
                    t = {k:c[k] for k in ('index','target_truth','r_norm','all_pass',
                        'elapsed_since_shot','shot_threshold','shot_interval')}
                    tw.writerow(dict(t,time_s=r['time'],asset=r['asset'],own_live_target=c['target_truth'] in engaged,
                        gates_json=json.dumps(c['gates'],ensure_ascii=False)))
    return ['fallback_decisions.csv','fallback_targets.csv']
