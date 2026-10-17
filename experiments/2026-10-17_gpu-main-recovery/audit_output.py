"""回収したmain出力を元Notebook payloadから独立再構成。stdlibだけで実施。"""
import ast
import base64
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import zipfile
from io_utils import read,sha
from control_contract import records,verify_clock
from configure import normalized

def source_audit(root,notebook):
    binding=read(root/'binding.json');tree=ast.parse(read(notebook)['cells'][0]['source'])
    payload=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ARCHIVE' for t in n.targets))
    with tempfile.TemporaryDirectory(prefix='gpu_main_patch_audit_') as folder:
        temp=Path(folder)
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(payload))) as z:
            for name in ['repo/handyrl/'+n for n in binding['handyrl_original_sha256']]+['helpers/patch_training.py']:
                path=temp/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read(name))
            for name in ('training_spec.json','reward_spec.json','storage_policy.json','gpu_budget.json','main_recovery_gate.json'):
                if z.read(name)!=(root/name).read_bytes():raise ValueError('execution design changed: '+name)
        spec=importlib.util.spec_from_file_location('patch_training',temp/'helpers/patch_training.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        from patch_runtime import patch_sources
        with patch.dict(sys.modules,patch_training=module):rebuilt=patch_sources(temp/'repo',binding['handyrl_original_sha256'])
        for name,item in rebuilt.items():
            if item['after']!=sha(root/'repo/handyrl'/name):raise ValueError('actual patch cannot be reproduced: '+name)
    for package,key in [('C0','c0_members'),('H4','h4_members')]:
        for name,pin in binding[key].items():
            if sha(root/'repo'/package/name)!=pin:raise ValueError('submitted package changed')

def controls_audit(root,spec):
    training=read(root/'training_spec.json');env=read(root/'environment.json');binding=read(root/'binding.json')
    if read(root/'gpu_budget.json')!=spec['gpu_budget']:raise ValueError('GPU cumulative budget changed')
    if read(root/'summary.json')['elapsed_seconds']>spec['execution_budget_seconds']:raise ValueError('cumulative GPU eight-hour limit exceeded')
    test=read(root/'selftest/selftest.json')
    if test['status']!='passed' or len(test['cases'])!=10 or not all(c['status']=='passed' for c in test['cases']) or not test['healthy_update_equal'] or test['valid_action_faults_rejected']!=3 or not test['masked_negative_inf_allowed'] or test['real_torch_weight_cache_cases']!=4:raise ValueError('native numeric/cache selftest incomplete')
    timings={}
    for mode in ('smoke','main'):
        result=read(root/(mode+'_verification.json'));configs={a:read(root/mode/a/'config.json') for a in ('A','B')}
        if result['status']!='passed' or result['gpu_uuid']!=env['gpu_uuid'] or normalized(configs['A'])!=normalized(configs['B']):raise ValueError('A/B hardware/config mismatch')
        paired={}
        for arm in ('A','B'):
            folder=root/mode/arm;report=read(folder/'arm_report.json');ready=read(folder/'ready.json');clock=read(folder/'clock.json');n=report['completed_matches']
            if configs[arm]['train_args']!={'Learner':training['train_args']}:raise ValueError('learning hyperparameters changed')
            from evidence_contract import verify_duration
            verify_duration(clock,10800 if mode=='main' else 1800)
            if not read(folder/'process_end.json')['normal_shutdown'] or read(folder/'process_end.json')['elapsed_seconds']>clock['deadline']-clock['t0']+300:raise ValueError('process shutdown incomplete/late')
            if not ready['initial_equal'] or not ready['optimizer_fresh'] or not ready['replay_fresh'] or ready['gpu_uuid']!=env['gpu_uuid'] or len(ready['workers'])!=2:raise ValueError('initial optimizer/replay/workers differ')
            if any(w['cuda'] or w['threads']!=1 or w['tensors']!=315 or not w['initial_equal'] for w in ready['workers']):raise ValueError('CPU generation actor differs')
            timings[mode+arm]=verify_clock(folder,report,clock)
            issued=records(folder/'issued.jsonl')
            if [e['index'] for e in issued]!=list(range(n)):raise ValueError('central issued order differs')
            cases=set();pairs=[]
            for i,info in enumerate(issued):
                epfile=folder/'episodes'/f'{i:04d}'/'episode.json';ep=read(epfile);context=read(folder/'initial_contexts'/f'{i:04d}.json')
                if ep['generation']!=info or info['seed']!=training['match_maker_seed']+i or info['learner_color']!=('Blue' if i%2==0 else 'Red') or context['seed']!=info['seed'] or context['expected_seed']!=info['seed']:raise ValueError('actual seed/side differs')
                if ep['replay_auditor_sha256']!=binding['payload_sha256']['helpers/training_adapter.py']:raise ValueError('actual replay auditor differs')
                adapter=ep['adapter']
                if len(adapter['trainable_players'])!=4 or adapter['outer_model_inferences'] or adapter['outer_distribution_samples']:raise ValueError('nonlearner entered replay/outer sampling')
                opponent=info['opponent']['Policy'];cases.add((opponent,info['learner_color']))
                if opponent=='FrozenL50' and (len(adapter['frozen_players'])!=4 or adapter['submitted_policy_calls']<=0):raise ValueError('submitted frozen Policy was not called')
                expected=('Initial' if i<2 else 'Learner') if arm=='A' and mode=='smoke' else ('H4' if i%4<2 else 'FrozenL50') if arm=='B' else None
                if expected is not None and opponent!=expected:raise ValueError('opponent sequence differs')
                if i<4 or i>=n-2:
                    if any(not (epfile.parent/b['file']).exists() for b in ep['blocks']):raise ValueError('protected rollout witness missing')
                pairs.append((info['seed'],info['learner_color'],info['scenario_sha256'],ep['initial_state_sha256']))
            if mode=='main':
                required={(p,c) for p in (('Initial','Learner') if arm=='A' else ('H4','FrozenL50')) for c in ('Blue','Red')}
                if n<16 or report['elapsed_seconds']<10800 or not required.issubset(cases):raise ValueError('main minimum/case coverage incomplete')
            elif n!=4:raise ValueError('smoke match count differs')
            weights=[r for p in (folder/'weight_loads').glob('*.jsonl') for r in records(p)]
            if not weights or any(w['outer_optimizer'] for w in weights):raise ValueError('weight audit absent/optimizer copied')
            paired[arm]=pairs
        common=min(len(paired['A']),len(paired['B']))
        if common<4 or paired['A'][:common]!=paired['B'][:common] or result['matched_initial_scenarios']!=list(range(common)):raise ValueError('physical/scenario pairing differs')
    if not read(root/'candidate_pair.json')['status']=='passed' or read(root/'candidate_pair.json')['selection_uses_scores']:raise ValueError('candidate pair not bound before scores')
    return dict(status='passed',actual_patch_reproduced=True,source_members_checked=18,clock_audits=timings,local_model_loads=0)
