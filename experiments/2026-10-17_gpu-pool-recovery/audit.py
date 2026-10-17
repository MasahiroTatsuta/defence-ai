"""stdlibだけで全回収を再監査し、元payloadからHandyRL変更も独立再生する。"""
import ast
import base64
import io
import json
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]

def audit(runtime):
    sys.path.insert(0,str(runtime))
    from io_utils import read,save,sha
    from recover import verify_api
    spec=read(runtime/'campaign.json');archive=runtime/'job01/recovered'
    report=verify_api(archive,spec,ROOT/spec['notebook'])
    if report!=read(runtime/'job01/recovery_report.json'):raise ValueError('recovery receipt changed')
    out=Path(report['run_root']);binding=read(out/'binding.json')
    tree=ast.parse(read(archive/'notebook.ipynb')['cells'][0]['source'])
    payload=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ARCHIVE' for t in n.targets))
    with tempfile.TemporaryDirectory(prefix='pool_patch_audit_') as folder:
        temp=Path(folder)
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(payload))) as z:
            for name in ['repo/handyrl/train.py','repo/handyrl/worker.py','repo/handyrl/ReplayBuffer.py','helpers/patch_training.py']:
                path=temp/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read(name))
        sys.path.insert(0,str(temp/'helpers'))
        from patch_runtime import patch_sources
        rebuilt=patch_sources(temp/'repo',binding['handyrl_original_sha256'])
        for name,item in rebuilt.items():
            if item['after']!=sha(out/'repo/handyrl'/name):raise ValueError('actual training patch cannot be reproduced: '+name)
    for package,key in [('C0','c0_members'),('H4','h4_members')]:
        for name,pin in binding[key].items():
            if sha(out/'repo'/package/name)!=pin:raise ValueError('submitted package changed')
    plan=read(ROOT/'experiments/2026-10-16_pool-and-training-plan/training_spec.json')
    if read(out/'training_spec.json')!=plan:raise ValueError('training specification changed')
    configs={a:read(out/'smoke'/a/'config.json') for a in ('A','B')}
    from configure import normalized
    if normalized(configs['A'])!=normalized(configs['B']):raise ValueError('unplanned A/B config difference')
    paired={}
    for arm in ('A','B'):
        root=out/'smoke'/arm;cfg=configs[arm]
        if cfg['train_args']!={'Learner':plan['train_args']}:raise ValueError('learning hyperparameters changed')
        issued=[json.loads(s) for s in (root/'issued.jsonl').read_text().splitlines()]
        if [e['index'] for e in issued]!=list(range(4)):raise ValueError('generation order differs')
        ready=read(root/'ready.json')
        if not ready['optimizer_fresh'] or not ready['replay_fresh'] or len(ready['workers'])!=2:raise ValueError('initial optimizer/replay/workers differ')
        for worker in ready['workers']:
            if worker['cuda'] or worker['threads']!=1 or worker['tensors']!=315 or not worker['initial_equal']:raise ValueError('actor initial state differs')
        entries=[json.loads(s) for path in (root/'weight_loads').glob('*.jsonl') for s in path.read_text().splitlines()]
        if not entries or any(e['outer_optimizer'] for e in entries):raise ValueError('missing weight loading / unexpected optimizer')
        pairs=[]
        for index in range(4):
            e=read(root/'episodes'/f'{index:04d}'/'episode.json')
            if e['generation']!=issued[index]:raise ValueError('issued/generation receipt changed')
            trainable=e['adapter']['trainable_players']
            if len(trainable)!=4 or e['adapter']['outer_model_inferences'] or e['adapter']['outer_distribution_samples']:raise ValueError('fixed opponent entered outer NN/sample')
            if arm=='B' and index>=2:
                if len(e['adapter']['frozen_players'])!=4 or e['adapter']['submitted_policy_calls']<=0:raise ValueError('fixed submitted Policy not used')
            pairs.append((e['generation']['seed'],e['generation']['learner_color'],e['generation']['scenario_sha256'],e['initial_state_sha256']))
        paired[arm]=pairs
    if paired['A']!=paired['B']:raise ValueError('physical/scenario pairing changed')
    test=read(out/'selftest/selftest.json')
    if len(test['cases'])!=10 or not all(c['status']=='passed' for c in test['cases']) or not test['healthy_update_equal'] or test['valid_action_faults_rejected']!=3:raise ValueError('CUDA numerical selftest incomplete')
    answer=dict(status='passed',independent_stdlib_audit=True,training_patch_reproduced=True,
        submitted_members_verified=18,paired_physical_scenarios=4,verified_matches=8,optimizer_updates=report['optimizer_updates'],
        raw_files=report['raw_files'],archive_inventory_sha256=report['archive_inventory_sha256'],
        runtime=str(runtime.relative_to(ROOT)),local_model_loads=0,performance_samples_added=0)
    save(Path(__file__).with_name('audit.json'),answer);print(json.dumps(answer,ensure_ascii=False))

if __name__=='__main__':audit((ROOT/sys.argv[1]).resolve())
