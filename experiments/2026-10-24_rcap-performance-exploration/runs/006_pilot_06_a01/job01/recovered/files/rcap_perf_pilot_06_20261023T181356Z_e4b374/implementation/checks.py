"""R0/Rcapの同条件、実設定、全記録、coldと候補計測中立性を独立検査。"""
import argparse
import copy
import hashlib
from itertools import zip_longest
from pathlib import Path
import sys
from contract import HERE,read,save,sha,verify_build,validate_card,expected_projection
from verify_neutrality import runtime_imports,verify_pair


def check_case(path,root=HERE):
    path=Path(path);plan=verify_build(root);card=read(path/'card.json');validate_card(card,plan)
    encoded,rows,stream,equal_stream,check_result,cold,digest,arrays=runtime_imports(root)
    metrics=read(path/'metrics.json');binding=read(Path(root)/'binding.json')
    if metrics['card']!=card or not metrics['completed'] or metrics['failure'] is not None or metrics['live_nr1'] or metrics['pending_deploy_records'] or metrics['performance_samples_added']!=0:raise ValueError('incomplete or intervened case')
    check_result(path,card);gate=cold(metrics)
    expected=expected_projection(card,plan,binding)
    if metrics['projection_sha256']!=expected or metrics['torch_threads']!=1:raise ValueError('wrong packages or thread count')
    probes=[('PoolFocal',card['variant'])]+([('PoolOpponent','F')] if 'PoolOpponent' in expected else [])
    for label,variant in probes:
        probe=read(path/(label+'_config_probe.json'))
        if probe['config_file_sha256']!=expected[label]['agent_config.json'] or probe['extra_forward_calls']!=0 or not probe['calls']:raise ValueError('actual config invocation missing')
        if any(row['returned_configuration']!=plan['agent_configs'][variant] for row in probe['calls']):raise ValueError('actual materialized config differs')
        if not probe['module_file'].endswith('/'+label+'/__init__.py'):raise ValueError('wrong actual package module')
    if {r['file'] for r in metrics['streams']}!={'common.jsonl.gz','decisions.jsonl.gz'}:raise ValueError('missing primary streams')
    for item in metrics['streams']:stream(path/item['file'],item)
    trace=read(path/'trace_manifest.json');truth=read(path/'truth_manifest.json')
    if not trace['completed'] or not truth['completed']:raise ValueError('physical/truth incomplete')
    stream(path/'trace.jsonl.gz',dict(frames=trace['frames'],bytes=trace['uncompressed_bytes'],sha256=trace['trace_sha256']))
    stream(path/'truth_events.jsonl.gz',truth['events']);stream(path/'shot_links.jsonl.gz',truth['shot_links'])
    common=list(rows(path/'common.jsonl.gz'));physical=list(rows(path/'trace.jsonl.gz'))
    if any(row['kind'] in ('policy_failure','invalid_nn') for row in common):raise ValueError('NN failure')
    calls=[r for r in common if r['kind']=='policy' and r['policy_kind']=='L50' and not r['done']]
    if not calls or any(not r['forward']['valid'] or r['forward']['hidden_elements']!=512 or sum(r['forward']['counts'].values())!=37 for r in calls):raise ValueError('invalid NN/hidden evidence')
    nn_colors=('Red','Blue') if card['opponent'] in ('C0','A25','B26') else (card['color'],)
    for color in nn_colors:
        if sum(r['cold_model'] for r in calls if r['agent'].startswith(color))!=1:raise ValueError('one cold model per team required')
    reset=[r for r in common if r['kind']=='reset_rng']
    if len(reset)!=1:raise ValueError('reset RNG missing/repeated')
    returned=[r for r in common if r['kind']=='step_return'];consumed=[r for r in common if r['kind']=='policy_reward'];all_calls=[r for r in common if r['kind']=='policy']
    if len(returned)!=trace['steps'] or [(r['time'],r['agent']) for r in consumed]!=[(r['time'],r['agent']) for r in all_calls]:raise ValueError('reward coverage differs')
    if len(physical)!=trace['frames'] or trace['frames']!=trace['steps']+1 or physical[0]['kind']!='reset':raise ValueError('missing physical frame')
    if hashlib.sha256(encoded(physical[0]['state'])).hexdigest()!=trace['initial_state_sha256']:raise ValueError('initial frame manifest differs')
    if any(r['kind']!='step' or r['index']!=i for i,r in enumerate(physical[1:],1)):raise ValueError('step sequence differs')
    if [(r['action_time'],r['time']) for r in returned]!=[(r['action_time'],r['state']['time']) for r in physical[1:]]:raise ValueError('returned reward alignment differs')
    config=read(path/'initial_config.json')
    if hashlib.sha256(encoded({k:config[k] for k in ('manager','factory')})).hexdigest()!=trace['config_sha256']:raise ValueError('config manifest differs')
    if card['measurement']=='baseline' and any(True for _ in rows(path/'decisions.jsonl.gz')):raise ValueError('baseline contains detail records')
    return dict(card=card,cold=gate,nn_calls=len(calls),raw_result_sha256=sha(path/'0/validation_results.json'))


def differences(left,right,path=()):
    if type(left)!=type(right):return [(path,left,right)]
    if isinstance(left,dict):
        if set(left)!=set(right):return [(path,left,right)]
        return [row for key in sorted(left) for row in differences(left[key],right[key],path+(key,))]
    if isinstance(left,list):
        if len(left)!=len(right):return [(path,left,right)]
        return [row for i,(a,b) in enumerate(zip(left,right)) for row in differences(a,b,path+(i,))]
    return [] if left==right else [(path,left,right)]


def comparison(left,right,root=HERE):
    paths=[Path(left),Path(right)];checked=[check_case(p,root) for p in paths]
    if [r['card']['variant'] for r in checked]!=['F','Rcap']:raise ValueError('ordered F/Rcap comparison required')
    cards=[r['card'] for r in checked]
    if any(cards[0][k]!=cards[1][k] for k in ('seed','color','opponent','pair_id','job_id')):raise ValueError('different comparison conditions')
    metrics=[read(p/'metrics.json') for p in paths]
    for key in ('python_version','python_executable','cpu_identity','cpu_affinity','worker_session','torch_config','torch_threads','torch_interop_threads','deterministic_algorithms','initial_rng'):
        if metrics[0][key]!=metrics[1][key]:raise ValueError('same CPU/environment/initial RNG differs: '+key)
    if not metrics[0]['cpu_identity']['model name'] or not metrics[0]['cpu_identity']['flags']:raise ValueError('CPU identity missing')
    configs=[{key:read(p/'initial_config.json')[key] for key in ('manager','factory')} for p in paths]
    delta=differences(*configs)
    expected=(('factory','Agent','Agent_0','config','shotThresholdTable',5),.5,1.)
    if delta!=[expected]:raise ValueError('config diff outside one allowed threshold: '+str([(r[0],r[1],r[2]) for r in delta])[:1500])
    encoded,rows,*_=runtime_imports(root)
    from verify_pair import normalizer
    norm=[normalizer(p) for p in paths]
    initial=[next(rows(p/'trace.jsonl.gz')) for p in paths]
    if encoded(norm[0].normalize(initial[0]))!=encoded(norm[1].normalize(initial[1])):raise ValueError('initial physical state differs')
    norm=[normalizer(p) for p in paths];count=0;first=None
    for a,b in zip_longest(rows(paths[0]/'common.jsonl.gz'),rows(paths[1]/'common.jsonl.gz')):
        if a is None or b is None or encoded(norm[0].normalize(a))!=encoded(norm[1].normalize(b)):
            first=dict(row=count,left_kind=None if a is None else a['kind'],right_kind=None if b is None else b['kind'],left_time=None if a is None else a.get('time'),right_time=None if b is None else b.get('time'));break
        count+=1
    scores=[]
    for path in paths:
        result=read(path/'0/validation_results.json');detail,=result['details'].values();scores.append(detail['scores'][checked[0]['card']['color']])
    return dict(status='passed',kind='same_cpu_F_Rcap_comparison',checked=checked,initial_physical_exact=True,initial_public_rng_exact=True,
        config_differences=[dict(path=list(expected[0]),old=.5,new=1.)],equal_common_prefix_rows=count,first_common_difference=first,
        focal_color=checked[0]['card']['color'],focal_scores=dict(F=scores[0],Rcap=scores[1]),score_difference_diagnostic_only=scores[1]-scores[0],performance_samples_added=0,
        cpp_rng_internal_state_captured=False,source_policy_factor_only=True)


def neutrality(left,right,root=HERE):
    checked=[check_case(p,root) for p in (left,right)]
    if any(r['card']['variant']!='Rcap' for r in checked):raise ValueError('same Rcap policy required')
    value=verify_pair(left,right,root)
    encoded,rows,*_=runtime_imports(root);plan=verify_build(root);table=plan['agent_configs']['Rcap']['shotThresholdTable']
    selected_index5=eligible=0
    for row in rows(Path(right)/'decisions.jsonl.gz'):
        if row['kind']!='mission_decision':continue
        index=int(row['original_action'][0]['shotThreshold'])
        if row['gate_config']['threshold']!=table[index]:raise ValueError('actual threshold does not match NN-selected index')
        if index==5:
            selected_index5+=1
            if row['gates'].get('range_ok') is True and .5<row['gates']['r_norm']<=1.0:eligible+=1
    value.update(kind='Rcap_recording_neutrality',checked=checked,selected_last_index=selected_index5,new_range_gate_passes=eligible,
        effect_activation_verified=eligible>0,activation_absence_does_not_trigger_score_or_seed_selection=True)
    return value


def check_job(run_root,job,root=HERE):
    run_root=Path(run_root);plan=verify_build(root)
    expected=[c for c in plan['cards'] if c['job_id']==job['id']]
    if job['cards']!=expected or {p.name for p in run_root.iterdir() if p.is_dir()}!={c['card_id'] for c in expected}:raise ValueError('job card coverage differs')
    pairs={}
    for card in expected:pairs.setdefault(card['pair_id'],[]).append(card)
    checked=[]
    for cards in pairs.values():
        if len(cards)!=2:raise ValueError('complete F/Rcap pair required')
        a,b=sorted(cards,key=lambda c:c['variant']!='F')
        checked.append(comparison(run_root/a['card_id'],run_root/b['card_id'],root))
    return dict(status='passed',job_id=job['id'],verified_matches=len(expected),verified_pairs=len(checked),pairs=checked,performance_samples_added=0)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run-root',type=Path,required=True);p.add_argument('--job',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():raise ValueError('fresh independent check path required')
    save(a.out,check_job(a.run_root,read(a.job)))
