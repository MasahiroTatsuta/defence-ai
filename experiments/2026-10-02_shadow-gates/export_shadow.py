"""Human-readable CSVs from already checked diagnostic sidecars; standard library."""
import csv
import gzip
import json
from pathlib import Path

from shadow_core import GATES


def load(path):
    with gzip.open(path,'rt') as stream:
        for line in stream:
            yield json.loads(line)


def stop_reason(row):
    if not row['candidates']:
        return 'no_observed_track'
    if row['requested_index'] < 0:
        return 'no_target_selected'
    for gate in ('track_available','launchable','simultaneous_ok','range_ok','interval_ok'):
        if row['normal_gates'].get(gate) is False:
            return gate+'_blocked'
    return 'fire_command_accepted' if row['normal_fire_accepted'] else 'unknown'


def export(dest, context):
    dest=Path(dest)
    if not json.loads((dest/'shadow_manifest.json').read_text())['enabled']:
        return []
    prefix=('case','candidate','seed','color')
    base={k:context[k] for k in prefix}
    target_fields=(*prefix,'time_s','asset','index','action_target','target_truth','selected',
        *GATES,'all_pass','r_norm','shot_threshold','shot_interval','elapsed_since_shot',
        'history_registered','history_default','flying_missiles','max_simultaneous','range_source',
        'h1_alternative','normal_stop_reason')
    decision_fields=(*prefix,'time_s','asset','requested_index','observed_track_count','normal_stop_reason',
        'normal_fire_accepted','h1_trigger_eligible','h1_has_alternative','measurement_seconds',
        'extra_launchable_calls','extra_range_calls','history_unchanged','rng_unchanged')
    target_path=dest/'shadow_targets.csv';decision_path=dest/'shadow_decisions.csv'
    with target_path.open('w',encoding='utf-8-sig',newline='') as tf,decision_path.open('w',encoding='utf-8-sig',newline='') as df:
        tw=csv.DictWriter(tf,fieldnames=target_fields);dw=csv.DictWriter(df,fieldnames=decision_fields)
        tw.writeheader();dw.writeheader()
        for r in load(dest/'shadow_gates.jsonl.gz'):
            common=dict(base,time_s=r['time'],asset=r['asset'],normal_stop_reason=stop_reason(r))
            dw.writerow(dict(common,observed_track_count=len(r['candidates']),
                **{k:r[k] for k in decision_fields if k not in common and k!='observed_track_count'}))
            for c in r['candidates']:
                values=dict(common,**c['gates'],**{k:v for k,v in c.items() if k!='gates'})
                tw.writerow({k:values[k] for k in target_fields})
    pipeline_path=dest/'weapon_pipeline.csv'
    fields=(*prefix,'time_s','phase','asset','alive','remaining_missiles','next_missile',
        'queue_available','capacity','queue_json','tracked_truths_json','commands_available',
        'from_agent_weapon_json','controller_weapon_json','sample_interval_s')
    with pipeline_path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for p in load(dest/'weapon_pipeline.jsonl.gz'):
            for fighter in p['fighters']:
                row=dict(base,time_s=p['time'],phase=p['phase'],sample_interval_s=p['sample_interval_s'])
                row.update({k:fighter[k] for k in ('asset','alive','remaining_missiles','next_missile','queue_available',
                    'capacity','commands_available')})
                for key in ('queue','tracked_truths','from_agent_weapon','controller_weapon'):
                    row[key+'_json']='' if fighter[key] is None else json.dumps(fighter[key],ensure_ascii=False,separators=(',',':'),allow_nan=False)
                writer.writerow(row)
    return [p.name for p in (target_path,decision_path,pipeline_path)]
