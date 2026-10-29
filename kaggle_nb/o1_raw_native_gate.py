"""O1_rawのnative固定batch票。旧票・未実行票・境界検査不足を拒否。stdlibのみ。"""
from kaggle_nb.o1_raw_boundary import CASES
from src.terminal_teacher_raw import CONTRACT_ID, SCORE_CONTRACT_ID
SCHEMA='o1-raw-fixed-batch-v4'
FLAGS=('exact_original_control_losses_gradients_adam_update','exact_sampled_batch_reference_control',
'exact_padding_reference_control','exact_predictions_and_rng','exact_dense_return_targets_losses_gradients',
 'exact_critic_target_response','padding_dense_return_unchanged','exact_real_values_and_padding',
 'strict_cpu_reload_of_updated_models','boundary_critic_value_gradients_nonzero','raw_candidate_matches_original_loss_math','positive_boundary_actor_advantage_changed')

def numeric_fault_reason(error,fault):
    """既存ガードによる数値拒否だけを認定し、別のValueErrorは伝播する。"""
    message=str(error)
    if isinstance(error,ValueError):
        if fault in ('nan','inf') and message=='nonfinite advantage':
            return 'actor_advantage_guard'
        if message=='nonfinite fixed-batch diagnostic' or message.startswith('nonfinite fixed-batch diagnostic: '):
            return 'fixed_result_numeric_guard'
    raise ValueError('unexpected numeric fault failure: '+fault+'/'+message) from error

def validate_responses(teacher_changes,critic_changes,actor_changes,required):
    for values in (teacher_changes,critic_changes,actor_changes):
        if set(values)!=required or any(type(v) is not bool for v in values.values()):
            raise ValueError('actual teacher/critic/actor change observations required')
    if teacher_changes!=critic_changes:
        raise ValueError('critic target response differs from float32 teacher batch change')
    if any(actor_changes[n] and not teacher_changes[n] for n in required):
        raise ValueError('identical teacher changed actor path')
    for mode in ('terminal','padding'):
        name='winner_multihit_positive:'+mode
        if not teacher_changes[name] or not actor_changes[name]:
            raise ValueError('positive raw target must exercise critic and actor paths')

def validate_report(r):
    if (r.get('schema')!=SCHEMA or r.get('teacher_contract')!=CONTRACT_ID or r.get('score_contract')!=SCORE_CONTRACT_ID
        or r.get('status')!='passed' or r.get('native') is not True or type(r.get('actor_return_weight')) is not int
        or r['actor_return_weight']!=1 or any(r.get(k) is not True for k in FLAGS)):
        raise ValueError('O1_raw native fixed-batch gate incomplete')
    if r.get('boundary_faults_rejected')!={'nan':True,'inf':True,'float32_loss_overflow':True}:raise ValueError('boundary numeric fault rejection missing')
    reasons=r.get('boundary_fault_reasons',{})
    if set(reasons)!={'nan','inf','float32_loss_overflow'}:raise ValueError('numeric rejection stage evidence missing')
    for fault,reason in reasons.items():
        allowed={'fixed_result_numeric_guard'}
        if fault in ('nan','inf'):allowed.add('actor_advantage_guard')
        if reason not in allowed:raise ValueError('unrecognized numeric rejection stage')
    required={'terminal','padding'}|{c+':'+m for c in CASES for m in ('terminal','padding')}
    proofs=r.get('terminal_batch_provenance',{})
    if set(proofs)!=required:raise ValueError('all real and synthetic terminal/padding cases required')
    changes=r.get('actor_value_changed_by_case',{})
    critic_changes=r.get('critic_value_changed_by_case',{})
    validate_responses(r.get('teacher_batch_changed_by_case',{}),critic_changes,changes,required)
    for m in ('terminal','padding'):
        if r.get(m+'_value_advantage_changed') is not changes[m]:raise ValueError('actor observation fields inconsistent')
        if r.get(m+'_value_target_changed') is not critic_changes[m]:raise ValueError('critic observation fields inconsistent')

    for name,p in proofs.items():
        mode=name.split(':')[-1]
        if p.get('mode')!=mode or any(p.get(k) is not True for k in ('real_trainer_batch_matches_replay','exact_other_batch_fields','exact_real_values_and_padding')) or len(p.get('terminal_windows',[]))!=4:
            raise ValueError('real replay provenance missing')
        for w in p['terminal_windows']:
            if mode=='padding' and (w['layout']['pad_before']<=0 or w['layout']['pad_after']<=0):raise ValueError('front/back padding required')
            if ':' in name:
                b=w.get('synthetic_boundary',{})
                if b.get('case')!=name.split(':')[0] or b.get('synthetic_teacher_only') is not True or b.get('actual_game_score') is not False:raise ValueError('synthetic provenance required')
                from src.terminal_teacher_raw import connect, digest
                probe=b.get('synthetic_probe',{})
                if digest(probe)!=b.get('synthetic_probe_digest'):raise ValueError('synthetic probe digest differs')
                _, receipt=connect(dict(outcome=probe['legacy_outcome'],score=probe['legacy_manager_score']),probe,'O1_raw')
                if receipt!=b.get('teacher_receipt'):raise ValueError('synthetic teacher receipt differs')

    if not r.get('gpu_uuid') or r['gpu_uuid']=='None':raise ValueError('GPU identity missing')
    for value in [r.get('batch_sha256','')]+list(r.get('source_sha256',{}).values()):
        if len(value)!=64 or any(c not in '0123456789abcdef' for c in value):raise ValueError('source/batch SHA required')
    if set(r.get('source_sha256',{}))!={'original','candidate'}:raise ValueError('both loss source pins required')
    return r


def validate_smoke_release(gate,source_archive_sha256):
    """旧O1の疎通完了票をraw本学習へ流用しない。全API回収票を要求。"""
    if (gate.get('status')!='all_o1_raw_smoke_api_outputs_verified'
        or gate.get('teacher_contract')!=CONTRACT_ID
        or gate.get('source_archive_sha256')!=source_archive_sha256):raise ValueError('fresh raw source smoke release required')
    for name in ('api_inventory_sha256','native_verification_sha256'):
        pin=gate.get(name,'')
        if not isinstance(pin,str) or len(pin)!=64 or any(c not in '0123456789abcdef' for c in pin):raise ValueError('API/native smoke evidence SHA required')
    if set(gate.get('fixed_batch_reports',{}))!={'Ctrain','O1_raw'} or set(gate.get('training',{}))!={'Ctrain','O1_raw'}:raise ValueError('both raw smoke arms required')
    for arm in ('Ctrain','O1_raw'):
        validate_report(gate['fixed_batch_reports'][arm]);r=gate['training'][arm]
        if type(r.get('completed_matches')) is not int or r['completed_matches']!=4 or type(r.get('optimizer_updates')) is not int or r['optimizer_updates']<32 or r.get('normal_shutdown') is not True:raise ValueError('four real completed episodes and32 updates required')
    return gate
