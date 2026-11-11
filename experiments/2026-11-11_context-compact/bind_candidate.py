"""Freeze the only learned candidate after GPU all-recovery gate, before CPU scores."""
import json,zipfile
from pathlib import Path
from common import HERE,read,save,sha,stamp
from canonical_package import make
from feature_contract import training_export_config

def bind():
    assert not (HERE/'candidate_binding.json').exists()
    gate=read(HERE/'gpu_main_gate.json');assert gate['status']=='all_raw_verified_and_budget_settled'
    out=Path(gate['output_root']);report=read(out/'checkpoint_verification.json');chosen=report['selected_checkpoint']
    assert report['base_all_315_tensors_exact'] and report['strict_CPU_reload']
    relative=Path(chosen['path']).relative_to('/kaggle/working/'+out.name)
    weight=out/relative;assert sha(weight)==chosen['sha256']
    initial=Path(read(HERE/'bootstrap_completion.json')['output_root'])
    zero=read(initial/'zero_manifest.json');assert sha(initial/'SwitchResidual_zero.zip')==zero['zip_sha256']
    with zipfile.ZipFile(initial/'SwitchResidual_zero.zip') as z:
        members={n:z.read(n) for n in z.namelist()}
    checkpoint=dict(kind='trained_context_residual_performance_pending',sha256=chosen['sha256'],epoch=chosen['epoch'],optimizer_updates=chosen['optimizer_updates'],
                    base_model_sha256=read(HERE/'protocol.json')['base_model_sha256'],gpu_main_gate_sha256=sha(HERE/'gpu_main_gate.json'))
    checkpoint_bytes=(json.dumps(checkpoint,ensure_ascii=False,indent=2)+'\n').encode()
    members.update({'model.pth':weight.read_bytes(),'checkpoint.json':checkpoint_bytes})
    # Context uses named critic outputs in constructor order. Preserve the actual
    # training recipe's order, even when JSON object values compare equal.
    model_config=read(out/'main/Pmix/config.json')['policy_config']['Learner']['model_config']
    model_config=training_export_config(json.loads(members['model_config.json']),model_config)
    members['model_config.json']=(json.dumps(model_config,ensure_ascii=False,indent=2)+'\n').encode()
    semantic=read(HERE/'semantic_gate.json')
    assert semantic['status']=='CPU_actual_recipe_loss_and_feature_order_passed'
    assert list(model_config['critic'])==semantic['context_critic_order']
    archive=make(members);folder=HERE/'candidate';folder.mkdir(exist_ok=False)
    # Settled training reservations include this export and two future final copies.
    used=sum(f.stat().st_size for base in (HERE/'gpu_runs',HERE/'gpu_failures') for f in base.rglob('*') if f.is_file())
    assert used+3*len(archive)<=read(HERE/'budget.json')['new_components_bytes']['training_all_raw']
    dest=folder/'SwitchResidual_candidate.zip';dest.write_bytes(archive)
    e=read(HERE/'gpu_runs/main/job01/execution.json')
    import hashlib
    result=dict(status='trained_candidate_locked_before_CPU_scores',at=stamp(),path=str(dest),zip_sha256=sha(dest),bytes=dest.stat().st_size,
                members_sha256={n:hashlib.sha256(v).hexdigest() for n,v in members.items()},model_sha256=chosen['sha256'],checkpoint=checkpoint,
                checkpoint_bytes=checkpoint_bytes.decode(),kernel_ref='masahirotatsuta/'+e['slug'],version=1,
                model_config_bytes=members['model_config.json'].decode(),context_critic_order=list(model_config['critic']),
                initial_zero_manifest=zero,gpu_main_gate_sha256=sha(HERE/'gpu_main_gate.json'),performance_improvement_confirmed=False,
                training_raw_plus_3_exports_upper_bytes=used+3*len(archive))
    save(HERE/'candidate_binding.json',result);return result

if __name__=='__main__':bind()
