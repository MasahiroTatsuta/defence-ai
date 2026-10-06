"""Stdlib fixtures from actual exports: exact gates, evidence and mutation rejection."""
import ast
import copy
from campaign_common import *


def reject(call):
    try:call()
    except (AssertionError,ValueError,KeyError):return
    raise AssertionError('invalid fixture accepted')


def main():
    p=plan();sys.path.append(str(FROZEN/'helpers'))
    for path in HERE.glob('*.py'):ast.parse(path.read_text())
    job,=p['jobs'];cells=codes(read(ROOT/job['notebook']))
    assert len(cells)==4
    for code in cells:ast.parse(code)
    literals={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(cells[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in
        ('COMP_SPEC','HELPER_FILES','COMP_FILES','EXTRA_FILES','EXTRA_SHA','DIAG_EXEC')}
    assert literals['COMP_SPEC']==read(RESUME/'manifest.json') and literals['DIAG_EXEC']==read(HERE/'execution.json')
    assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in {**literals['HELPER_FILES'],**literals['COMP_FILES']}.items()}==p['core_helper_sha256']
    assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in literals['EXTRA_FILES'].items()}==p['extra_helper_sha256']
    assert cells[3]==(HERE/'run_diagnostic.py').read_text()
    from evidence_verify import verify_data
    from ammo_core import field,tree_hash
    old=ROOT/'experiments/2026-10-05_tf2f-ammo-diagnostic'
    run=next((old/'job02/recovered/files').glob('cpu_ammo*'))
    config=read(run/'payload/eval/SubmissionAgent/model_config.json')
    fixtures={}
    for label in ('A_original','TF2F_original','TF2F_repeat','TF2F_restored'):
        raw=read(run/'replays/condition00'/label/'result.json')
        mode='A' if label=='A_original' else 'TF2F'
        pin=next(s for s in p['states'] if s['condition_index']==0 and s['variant']==mode)
        entry=pin['entry'];encoded=read(ROOT/pin['source_directory']/entry['full_input_file'])
        before=dict(observation=raw['observation'],hidden=encoded['hidden_before'],rng_before=encoded['rng_before'],
            step_arguments=['dict',[['agent',['str',entry['agent']]],['done',['bool',False]],['info',['dict',[]]],['reward',['float',0.0.hex()]]]],
            model_config=config,source_snapshot_sha256=entry['sha256'],asset=entry['asset'],time_s=entry['time_s'],
            action_space=dict(kind='Tuple',spaces=[dict(kind='Dict',spaces=[[key,dict(kind='Discrete',n=n,start=0)] for key,n in
                zip(('pitch','shotInterval','shotThreshold','target','turn'),(9,5,6,6,11))])]))
        result=dict(raw,status='single_forward_recorded',non_ammo_actual_model_arguments_unchanged=True)
        checks=dict(action=result['action']==entry['action'],hidden=result['hidden_after']==encoded['hidden_after'],
            rng=result['rng_after']==encoded['rng_after'],logits=result['policy_logits']==encoded['policy_logits'],
            model_arguments=result['actual_model_arguments']==encoded['actual_model_arguments'],observation=result['observation']==encoded['observation'])
        result.update(original_checks=checks,original_reproduced=all(checks.values()))
        remaining=2. if label=='TF2F_restored' or mode=='A' else 1.
        verify_data(result,before,result['actual_model_arguments'],entry,encoded,remaining,config)
        fixtures[label]=(result,before,entry,encoded,remaining)
    result,before,entry,encoded,remaining=fixtures['TF2F_original']
    bad=copy.deepcopy(before);bad['hidden']=fixtures['A_original'][0]['hidden_after']
    reject(lambda:verify_data(result,bad,result['actual_model_arguments'],entry,encoded,remaining,config))
    bad=copy.deepcopy(result);field(field(bad['observation'],'observation_mask'),'friend_missile')[3]='00'*len(bytes.fromhex(field(field(bad['observation'],'observation_mask'),'friend_missile')[3]))
    reject(lambda:verify_data(bad,before,bad['actual_model_arguments'],entry,encoded,remaining,config))
    bad=copy.deepcopy(result);bad['original_reproduced']=False
    reject(lambda:verify_data(bad,before,bad['actual_model_arguments'],entry,encoded,remaining,config))
    # A healthy mismatching transition is evidence, never an original-match pass.
    result,before,entry,encoded,remaining=fixtures['A_original']
    bad=copy.deepcopy(result)
    changed_hidden=copy.deepcopy(encoded['hidden_after'])
    import struct
    def alter_array(node):
        if node[0]=='array':
            blob=bytearray.fromhex(node[3]);value=struct.unpack('<f',blob[:4])[0]
            blob[:4]=struct.pack('<f',value+.125);node[3]=blob.hex();return True
        for item in node[1]:
            child=item[1] if node[0]=='dict' else item
            if alter_array(child):return True
        return False
    assert alter_array(changed_hidden)
    from logits_check import check_hidden_tree,decode_array,inspect
    values,h=check_hidden_tree(changed_hidden)
    bad.update(hidden_after=changed_hidden,hidden_after_sha256=h)
    bad['logits_validation']=inspect(decode_array(bad['policy_logits'])[0],bad['logits_validation']['layout'],values)
    bad['original_checks']['hidden']=False;bad['original_reproduced']=False
    verify_data(bad,before,bad['actual_model_arguments'],entry,encoded,remaining,config)
    from evidence_core import diagnostic_gate
    names=('original','repeat','monitored','monitored_repeat')
    rows={name:{tag:copy.deepcopy(result) for tag in names} for name in ('success_state','failed_state')}
    assert diagnostic_gate(rows)['resume_allowed']
    rows['failed_state']={tag:copy.deepcopy(bad) for tag in names}
    gate=diagnostic_gate(rows)
    assert gate['identical_input_repeats_equal'] and gate['additional_monitor_neutral'] and not gate['resume_allowed']
    rows['failed_state']['monitored']['action']=[dict(turn=0)]
    assert not diagnostic_gate(rows)['additional_monitor_neutral'] and not diagnostic_gate(rows)['resume_allowed']
    rows['failed_state']['repeat']['rng_after_sha256']='bad'
    assert not diagnostic_gate(rows)['identical_input_repeats_equal']
    # Evidence save must precede the strict original-match assertion.
    source=(HERE/'evidence_one.py').read_text()
    assert source.index("save(dest/'result.json',result)")<source.index('if strict and not changed:')
    tree=ast.parse(source)
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='step']
    assert len(calls)==1 and 'policy.step(copy.deepcopy' not in source
    assert "save(dest/'before.json'" in source and "save(dest/'actual_model_arguments.json'" in source
    assert "save(Path(sys.argv[3])/'exception.json'" in source
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('manual_seed','seed','set_rng_state') for n in ast.walk(tree))
    runner=ast.parse((HERE/'run_diagnostic.py').read_text())
    conditional=next(n for n in runner.body if isinstance(n,ast.Try))
    assert any(isinstance(n,ast.If) and ast.unparse(n.test)=="gate['resume_allowed']" for n in conditional.body)
    from verify_campaign import aggregate
    report=dict(status='job_complete_raw_verified',campaign_id=p['campaign_id'],replay_snapshots_verified=0,
        diagnostic_gate=gate,replay_results=[])
    aggregate_result=aggregate([report],p)
    assert aggregate_result['status']=='diagnostic_complete_resume_blocked' and aggregate_result['total_ammo_replay_inferences_verified']==4
    report.update(replay_snapshots_verified=8,replay_results=[{},{}]);report['diagnostic_gate']=dict(resume_allowed=True)
    assert aggregate([report],p)['status']=='complete_remaining8' and aggregate([report],p)['total_ammo_replay_inferences_verified']==12
    assert aggregate([report],p)['performance_samples_added']==0 and aggregate([report],p)['primary']=='no_candidate_selected'
    assert not any(n=='numpy' or n=='torch' or n=='ray' or n.startswith('ASRCAISim1') for n in sys.modules)
    save(HERE/'verification.json',dict(status='passed',campaign_id=p['campaign_id'],groups=10,
        checks=['Notebook_4_AST_core_and_extra_helper_SHA','four_actual_old_exports_exactly_checked',
            'bad_hidden_mask_and_original_flag_rejected','healthy_mismatch_recorded_but_gate_blocked',
            'repeat_monitor_and_RNG_mismatch_block_resume','full_evidence_saved_before_strict_assert',
            'one_forward_no_warmup_or_reseeding','same_Notebook_conditional_resume_order',
            'blocked_vs_complete_counts_no_selection','no_local_model_or_pickle_load'],
        implementation_sha256={f.name:sha(f) for f in HERE.glob('*.py')},
        kaggle_full_model_compatibility='not_yet_verified',local_model_started=False,snapshot_loaded_locally=False))
    print('軽量/原票fixture10群成功。Kaggle実NNは未確認。')


if __name__=='__main__':main()
