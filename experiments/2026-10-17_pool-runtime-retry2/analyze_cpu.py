"""回収済み全カードだけを事前固定のseed単位統計へ渡す。未完了から採用しない。"""
import csv
import argparse
from decimal import Decimal
import importlib.util
import json
from pathlib import Path
from pool_data import read,sha,save


def model_identity(binding):
    return dict(c0_members=binding['c0_members'],trained={name:dict(checkpoint=v['checkpoint'],certificate_sha256=v['certificate_sha256'])
                for name,v in binding['trained'].items()})


def analyze(plan,track,stage,recovered_runs,selected_receipt=None):
    plan=Path(plan);proof=read(plan/'verification.json')
    for name,pin in proof['design_artifacts_sha256'].items():
        if sha(plan/name)!=pin: raise ValueError('preregistered design changed')
    expected={r['card_id']:r for r in csv.DictReader((plan/'cards.csv').open(newline=''))
              if r['track']==track and r['stage']==stage}
    if stage not in ('exploration','confirmation') or not expected: raise ValueError('not a performance stage')
    scores=[];seen=set();model_bindings=[]
    for report_path in recovered_runs:
        report=read(report_path)
        if report['status']!='api_and_all_files_verified': raise ValueError('API recovery not complete')
        root=Path(report['run_root']);archive=root.parent.parent
        from recover import verify_api
        campaign=read(root/'campaign.json');outer_job=read(root/'job.json')
        repo=Path(__file__).resolve().parents[2]
        if verify_api(archive,outer_job,campaign,repo/outer_job['notebook'])!=report:
            raise ValueError('recovery evidence changed')
        run=root/'run';job=read(run/'job.json');binding=read(run/'binding.json')
        if binding['plan_verification_sha256']!=sha(plan/'verification.json'):
            raise ValueError('runtime belongs to a different plan')
        if stage=='confirmation' and (selected_receipt is None or binding.get('selection_receipt_sha256')!=sha(selected_receipt)):
            raise ValueError('selection was not bound before confirmation')
        model_bindings.append(model_identity(binding))
        state=read(run/'summary.json')
        if state['status']!='complete_pending_api_recovery': raise ValueError('incomplete source run')
        for group in job['blocks']:
            for card in group:
                key=card['card_id']
                if key in seen or key not in expected: raise ValueError('duplicate/unexpected card')
                if any(str(card[k])!=expected[key][k] for k in expected[key]): raise ValueError('card changed')
                seen.add(key)
                raw=json.loads((run/'matches'/key/'0/validation_results.json').read_bytes(),parse_float=Decimal)
                detail,=raw['details'].values()
                if raw['status']!='success' or detail['error']: raise ValueError('invalid match')
                scores.append(dict(seed=card['seed'],opponent=card['opponent'],color=card['color'],variant=card['variant'],
                                   score=detail['scores'][card['color']]))
    if seen!=set(expected) or any(b!=model_bindings[0] for b in model_bindings): raise ValueError('incomplete matrix or changed weights')
    module_spec=importlib.util.spec_from_file_location('pool_statistics',plan/'analysis_rules.py')
    rules=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(rules)
    spec=read(plan/'comparison_spec.json');seeds=spec['seed_reservations'][track][stage]
    bm=seeds[:5 if stage=='exploration' else 10]
    contrasts=[('NR1','C0')] if track=='NR1' else [('A','C0'),('B','C0'),('B','A')]
    reports={c+'-'+r:rules.aggregate_difference(scores,seeds,bm,c,r) for c,r in contrasts}
    selected=None;confirmation=None
    if stage=='exploration':
        selected=('NR1' if reports['NR1-C0']['eligible'] else None) if track=='NR1' else rules.select_training_candidate({k:reports[k+'-C0'] for k in ('A','B')})
    else:
        if selected_receipt is None: raise ValueError('selection must be bound before confirmation')
        prior=read(selected_receipt);selected=prior['selected']
        if prior['track']!=track or prior['stage']!='exploration' or prior['plan_verification_sha256']!=sha(plan/'verification.json'):
            raise ValueError('wrong selection source')
        if prior['model_identity']!=model_bindings[0]: raise ValueError('checkpoint changed after exploration')
        if track=='T1': confirmation=rules.confirm_training_candidate(selected,reports)
        elif selected!='NR1': raise ValueError('NR1 was not selected')
        else: confirmation=dict(improved_candidate='NR1' if reports['NR1-C0']['eligible'] else None)
    return dict(track=track,stage=stage,selected=selected,confirmation=confirmation,reports=reports,
                plan_verification_sha256=sha(plan/'verification.json'),model_identity=model_bindings[0],
                matches=len(scores),auto_submit=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('track',choices=['T1','NR1'])
    p.add_argument('stage',choices=['exploration','confirmation']);p.add_argument('--recovery-report',action='append',required=True)
    p.add_argument('--selection');p.add_argument('--output',required=True);a=p.parse_args()
    result=analyze(a.plan,a.track,a.stage,a.recovery_report,a.selection)
    with Path(a.output).open('x') as f: f.write(json.dumps(result,ensure_ascii=False,indent=2,default=str,allow_nan=False)+'\n')
