"""KaggleのGPU生成・replay・更新・保存を実データで検査。CPU版で重みを再読込する。"""
import argparse
import bz2
from pathlib import Path
import sys
from io_utils import read,save,sha,digest
from control_contract import select_checkpoint,verify_clock
from retention import check_episode_blocks,usage,CAP

def verify(out,mode):
    import torch,cloudpickle
    from training_adapter import audit_moments
    spec=read(out/'training_spec.json');binding=read(out/'binding.json');environment=read(out/'environment.json')
    if environment['status']!='passed':raise ValueError('environment not verified')
    initial=torch.load(out/'repo/C0/model.pth',map_location='cpu',weights_only=True)
    results={};all_scenarios={};certificates={}
    if usage(out)>CAP:raise ValueError('GPU output exceeds one GiB')
    for arm in ('A','B'):
        root=out/mode/arm;report=read(root/'arm_report.json');ready=read(root/'ready.json');clock=read(root/'clock.json')
        if list((root/'numeric_diagnostics').rglob('failure.json')) or list((root/'episodes').glob('*/failure.json')):raise ValueError('diagnostics recorded a failure')
        if not list((root/'weight_loads').glob('*.jsonl')):raise ValueError('actual weight loading was not recorded')
        if not report['normal_shutdown'] or not read(root/'process_end.json')['normal_shutdown']:raise ValueError('incomplete shutdown')
        if report['gpu_uuid']!=environment['gpu_uuid'] or not ready['initial_equal'] or not all(w['initial_equal'] and not w['cuda'] and w['threads']==1 for w in ready['workers']):raise ValueError('initial/hardware mismatch')
        timing=verify_clock(root,report,clock)
        generated=[];scenarios={};retained=0;pruned=0
        for file in sorted((root/'episodes').glob('*/episode.json')):
            ep=read(file);info=ep['generation'];idx=info['index'];scenarios[idx]=(info['scenario_sha256'],ep['initial_state_sha256'])
            if ep['replay_auditor_sha256']!=binding['payload_sha256']['helpers/training_adapter.py']:raise ValueError('generation-time replay auditor changed')
            if ep['status']!='passed' or ep['actor_cuda'] or ep['actor_torch_threads']!=1:raise ValueError('episode failed/incorrect actor device')
            if info['seed']!=spec['match_maker_seed']+idx or info['learner_color']!=('Blue' if idx%2==0 else 'Red'):raise ValueError('generation seed/color changed')
            checks=check_episode_blocks(file,ep,audit_moments,lambda blob:cloudpickle.loads(bz2.decompress(blob)))
            retained+=checks['retained_blocks'];pruned+=checks['pruned_blocks']
            generated.append(ep)
        n=report['completed_matches']
        for idx in set(range(min(4,n)))|set(range(max(0,n-2),n)):
            witness=root/'episodes'/f'{idx:04d}'/'episode.json'
            if not witness.exists() or any(not (witness.parent/b['file']).exists() for b in read(witness)['blocks']):raise ValueError('protected first/last rollout witness missing')
        if len(generated)!=n or report['replay']['records']!=4*n or report['replay']['untrainable_records']!=0:raise ValueError('replay exclusion/count mismatch')
        if list(scenarios)!=list(range(n)):raise ValueError('issued/completed generation index gap')
        if mode=='smoke':
            expected=['Initial','Initial','Learner','Learner'] if arm=='A' else ['H4','H4','FrozenL50','FrozenL50']
            if n!=4 or report['optimizer_updates']<32 or [e['generation']['opponent']['Policy'] for e in generated]!=expected:raise ValueError('smoke forced cases incomplete')
        else:
            if n<16 or report['optimizer_updates']<1000 or report['epoch']<3 or report['elapsed_seconds']<10800:raise ValueError('main training below minimum')
            cases={(e['generation']['opponent']['Policy'],e['generation']['learner_color']) for e in generated}
            expected={(p,c) for p in (('Initial','Learner') if arm=='A' else ('H4','FrozenL50')) for c in ('Blue','Red')}
            if not expected.issubset(cases):raise ValueError('main opponent/color coverage incomplete')
            if arm=='B' and any(e['generation']['opponent']['Policy']!=('H4' if i%4<2 else 'FrozenL50') for i,e in enumerate(generated)):raise ValueError('B opponent cycle differs')
        checkpoints=[read(p) for p in (root/'training/policies/checkpoints').glob('Learner-*.json')]
        selected=select_checkpoint(checkpoints,clock['deadline']-clock['t0'],mode);path=Path(selected['path'])
        if not path.resolve().is_relative_to(root.resolve()) or sha(path)!=selected['sha256']:raise ValueError('checkpoint mismatch')
        final=torch.load(path,map_location='cpu',weights_only=True)
        if set(final)!=set(initial) or any(final[k].dtype!=v.dtype or final[k].shape!=v.shape for k,v in initial.items()):raise ValueError('checkpoint architecture differs')
        if not all(torch.isfinite(v).all().item() for v in final.values()) or not any(not torch.equal(final[k],v) for k,v in initial.items()):raise ValueError('nonfinite/unchanged checkpoint')
        if sha(root/'spaces.pkl')!=ready['spaces_sha256']:raise ValueError('recorded spaces changed')
        obs,action,aux=cloudpickle.loads((root/'spaces.pkl').read_bytes())
        from C0.R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL
        from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
        config=dict(spec['model_config'],custom_classes={},auxiliary_task_truth_space=aux)
        model=R8ContestTorchNNSampleForHandyRL(obs,action,getActionDistributionClass(action),config)
        model.load_state_dict(final,strict=True);model.eval()
        results[arm]=dict(status='passed',arm=arm,mode=mode,completed_matches=n,optimizer_updates=report['optimizer_updates'],
            selected_checkpoint=str(path.relative_to(out)),checkpoint_sha256=sha(path),selected_elapsed_seconds=selected['elapsed_seconds'],
            epoch=selected['epoch'],selected_optimizer_updates=selected['optimizer_updates'],gpu_uuid=report['gpu_uuid'],strict_cpu_load=True,all_finite=True,changed=True,replay_learner_only=True,
            clock_audit=timing,retained_rollout_blocks=retained,pruned_rollout_blocks=pruned,
            tensor_audit_scope='all blocks at generation; retained blocks independently replayed; pruned blocks checked by pinned receipts')
        all_scenarios[arm]=scenarios
        if mode=='main':
            cert=dict(status='passed',arm=arm,distribution_version='1.1.0',initial_weight_sha256=binding['initial_weight_sha256'],
                model_config_sha256=binding['c0_members']['model_config.json'],agent_config_sha256=binding['c0_members']['agent_config.json'],
                plan_verification_sha256=binding['plan_verification_sha256'],selection='last_atomic_checkpoint_before_deadline',
                full_state_dict_checked=True,cpu_load=True,all_finite=True,changed_from_initial=True,normal_shutdown=True,bound_before_cpu_scores=True,
                elapsed_seconds=report['elapsed_seconds'],selected_elapsed_seconds=selected['elapsed_seconds'],optimizer_updates=selected['optimizer_updates'],
                epoch=selected['epoch'],completed_matches=n,checkpoint=str(path.relative_to(root)),sha256=sha(path))
            certificates[arm]=cert
    common=sorted(set(all_scenarios['A'])&set(all_scenarios['B']))
    if not common or any(all_scenarios['A'][i]!=all_scenarios['B'][i] for i in common):raise ValueError('A/B initial scenarios differ at same generation index')
    if results['A']['gpu_uuid']!=results['B']['gpu_uuid']:raise ValueError('A/B GPU UUID differs')
    test=read(out/'selftest/selftest.json')
    if test['status']!='passed' or not test['healthy_update_equal'] or len(test['cases'])!=10 or test['valid_action_faults_rejected']!=3 or not test['masked_negative_inf_allowed'] or test['real_torch_weight_cache_cases']!=4:raise ValueError('GPU numerical/cache selftest failed')
    # 両群/共通初期条件の合格後に、スコアを参照せず2本を一括でbindする。
    if mode=='main':
        save(out/'candidate_pair.json',dict(status='passed',selection_uses_scores=False,arms=certificates))
        for arm,certificate in certificates.items():save(out/mode/arm/'candidate_certificate.json',certificate)
    answer=dict(status='passed',mode=mode,arms=results,matched_initial_scenarios=common,
                gpu_uuid=results['A']['gpu_uuid'],performance_samples_added=0,main_started=mode=='main')
    save(out/(mode+'_verification.json'),answer)
    return answer

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('out',type=Path);parser.add_argument('mode',choices=['smoke','main']);a=parser.parse_args()
    print(verify(a.out.resolve(),a.mode)['status'])
