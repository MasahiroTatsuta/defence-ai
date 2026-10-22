"""凍結原票/ZIPから8診断を生成する。ML import・API・native実行なし。"""
import ast
import hashlib
import shutil
import zipfile
from pathlib import Path
from contract import HERE, read, save, sha

ROOT = HERE.parents[2] if HERE.name == 'implementation' else HERE.parents[1]
PREVIOUS = ROOT / 'experiments/2026-10-21_r0-extra-rest'
DIAG = ROOT / 'experiments/2026-10-22_public-loss-diagnosis'
IMPLEMENTATION = ['contract.py', 'mission_hooks.py', 'mission_truth.py', 'verify_neutrality.py', 'run.py']


def generated_worker(source):
    changes = {
        'from native_hooks import NativeHooks': 'from mission_hooks import MissionHooks as NativeHooks\nfrom contract import verify_worker_inputs',
        'from truth import Truth': 'from mission_truth import MissionTruth as Truth',
        "card,spec=read(card_path),read(spec_path)": "verify_worker_inputs(dest,card_path,spec_path)\n    card,spec=read(card_path),read(spec_path)",
        'focal=NativeHooks(live,common,decisions,live=live)': "focal=NativeHooks(card['measurement']=='detail',common,decisions,live=False)",
        'answer=step(actions)': 'truth.begin_step(before)\n            answer=step(actions)\n            common.write(dict(kind="step_return",time=float(instance.env.manager.getElapsedTime()),\n                action_time=before,rewards=native(answer[1]),terminated=native(answer[2]),truncated=native(answer[3])))',
    }
    for old, new in changes.items():
        if source.count(old) != 1:
            raise ValueError('worker source contract changed: ' + old)
        source = source.replace(old, new)
    ast.parse(source, feature_version=(3, 10))
    return source


def prepare():
    if (HERE / 'execution_started.json').exists():
        raise ValueError('cannot regenerate after execution allocation')
    proof = read(PREVIOUS / 'completion.json')
    if sha(PREVIOUS / 'completion.json') != 'd62535380e12f06b60a6b6003f40440eb12ef1167173d44aa024b2560a8b0220':
        raise ValueError('performance source changed')
    if proof['campaign_sha256'] != sha(PREVIOUS / 'campaign.json'):
        raise ValueError('campaign source changed')
    campaign = read(PREVIOUS / 'campaign.json')
    diagnosis_proof = read(DIAG / 'verification.json')
    cases_path = DIAG / 'diagnostic_cases.json'
    if sha(cases_path) != diagnosis_proof['output_sha256']['diagnostic_cases.json']:
        raise ValueError('diagnostic case selection changed')
    cases = read(cases_path)['cases']
    if [(c['opponent'], c['color'], c['seed']) for c in cases] != [
        ('H4', 'Red', 26110146), ('C0', 'Blue', 26110140),
        ('A25', 'Red', 26110141), ('B26', 'Blue', 26110140)]:
        raise ValueError('preselected conditions differ')
    zip_path = ROOT / 'submissions/learnerr0_e30_20261022_candidate.zip'
    if sha(zip_path) != '62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13':
        raise ValueError('fixed R0 ZIP differs')
    with zipfile.ZipFile(zip_path) as z:
        if z.testzip() is not None or len(z.namelist()) != 13 or len(set(z.namelist())) != 13:
            raise ValueError('invalid ZIP')
        members = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
        if members != campaign['cpu_binding']['packages']['R0']['members']:
            raise ValueError('ZIP/package binding differs')
        source = z.read('R8ContestPyAgentSample01.py').decode()
        builders = {n.name: ast.get_source_segment(source, n) for n in ast.walk(ast.parse(source))
                    if isinstance(n, ast.FunctionDef) and n.name.startswith('make') and ('Observation' in n.name or n.name in ('makeObs', 'makeActionMask'))}
        schema = dict(agent_sha256=members['R8ContestPyAgentSample01.py'], builders=builders,
                      model_config=__import__('json').loads(z.read('config.json')),
                      agent_args=__import__('json').loads(z.read('args.json')),
                      semantics=dict(enemy='observed lastTrackInfo order; target index = track index + 1; zero = no shot',
                          friend='parent then shared friends; view names align to original ourMotion/ourObservables',
                          masks='original observation_mask/action_mask; no unobserved entries treated as valid',
                          enemy_missile='sensor Track2D; no truth distance/role appended'))
    runtime = HERE / 'build/runtime'
    runtime.mkdir(parents=True, exist_ok=True)
    pins = campaign['helpers_sha256']
    if set(pins) != {p.name for p in (PREVIOUS / 'runtime').glob('*.py')}:
        raise ValueError('inherited helper set differs')
    for name, digest in pins.items():
        if sha(PREVIOUS / 'runtime' / name) != digest:
            raise ValueError('inherited helper changed: ' + name)
        shutil.copyfile(PREVIOUS / 'runtime' / name, runtime / name)
    (runtime / 'pool_worker.py').write_text(generated_worker((PREVIOUS / 'runtime/pool_worker.py').read_text()))
    for name in IMPLEMENTATION:
        ast.parse((HERE / name).read_text(), feature_version=(3, 10))
        shutil.copyfile(HERE / name, runtime / name)
    cards = []
    for index, case in enumerate(cases, 1):
        for position, mode in enumerate(('baseline', 'detail'), 1):
            block = f'mission_{index:02d}_{case["opponent"]}_{case["color"]}_{case["seed"]}'
            cards.append(dict(card_id=block + '_' + mode, block_id=block, pair_id=block,
                              phase='diagnostic', stage='mission_diagnostic', variant='R0', measurement=mode,
                              opponent=case['opponent'], color=case['color'], seed=case['seed'],
                              position=position, source_card_id=case['card_id']))
    plan = dict(campaign_id='r0_mission_detail_neutrality_20261022', status='implemented_not_connected_not_started',
                preimplementation_commit='14719476', cards=cards, performance_samples_added=0,
                selected_zip_sha256=sha(zip_path), selected_members=members,
                source_cases=cases,
                h4_members=campaign['archives']['H4']['members'],
                base_files={k.removeprefix('payload/eval/'): v for k, v in campaign['bundle_files'].items() if k.startswith('payload/eval/')},
                action_seconds=3.0, memory_gib=7.5, cpu_count=4, offline=True, warmup=False,
                per_match_seconds=1800, per_match_cap_bytes=128 * 1024**2,
                uncompressed_match_cap_bytes=2 * 1024**3, runtime_seconds=14400,
                total_output_cap_bytes=5 * 1024**3, min_free_bytes=12 * 1024**3,
                baseline_retained_bytes=read(ROOT / 'experiments/2026-10-22_r0-final-zip/completion.json')['all_retained_plus_existing_zips_bytes'],
                resource_reservation_live=False, kaggle_execution_connected=False,
                first_pair_gate='API saved version + all originals + independent exact neutral pair audit',
                cpp_rng_internal_state_captured=False, original_loss_reproduction_required_for_neutrality=False,
                source_pins={str(p.relative_to(ROOT)): sha(p) for p in [PREVIOUS / 'completion.json', PREVIOUS / 'campaign.json', cases_path]},
                inherited_helpers=pins)
    save(HERE / 'plan.json', plan)
    save(HERE / 'binding.json', campaign['cpu_binding'])
    save(HERE / 'observation_schema.json', schema)
    files = list(HERE.glob('*.py')) + [HERE / n for n in ['plan.json', 'binding.json', 'observation_schema.json']] + list(runtime.glob('*.py'))
    save(HERE / 'build_manifest.json', dict(files={str(p.relative_to(HERE)): sha(p) for p in files},
        runtime_files=sorted(p.name for p in runtime.glob('*.py')),
        worker_patch='imports + pre-import binding check + focal measurement switch + step context/reward return only',
        runtime_original_sha256=sha(PREVIOUS / 'runtime/pool_worker.py')))
    print('Prepared 4 fixed pairs / 8 diagnostic cards; no native execution or POST')


if __name__ == '__main__':
    prepare()
