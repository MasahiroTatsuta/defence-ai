"""保存原票だけからD0の全挙動一致・項目配賦を検査。ローカルはstdlibのみ。"""
import copy
from decimal import Decimal, localcontext
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys
from itertools import zip_longest


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def checked_stream(root, receipt):
    h, size, rows = hashlib.sha256(), 0, []
    with gzip.open(Path(root) / receipt['file'], 'rb') as f:
        for line in f:
            h.update(line)
            size += len(line)
            rows.append(json.loads(line))
    if (h.hexdigest(), size, len(rows)) != (receipt['sha256'], receipt['bytes'], receipt.get('rows', receipt.get('frames'))):
        raise ValueError('missing/truncated/changed stream: ' + receipt['file'])
    return rows


def normalized_config(config, detail, models):
    config = copy.deepcopy(config)
    if detail:
        names = {'MyReward01-1': 'D0BasicReward', 'MyRewardSample01': 'D0R8ContestPyRewardSample01',
                 'MyReward02': 'D0R8ContestPyRewardSample02'}
        for name, cls in names.items():
            entry = config['factory']['Reward'][name]
            if entry['class'] != cls or entry['config'] != models[name]['config']:
                raise ValueError('unexpected detail reward class/config')
            entry['class'] = models[name]['class']
    # 出力先を含み得るmatch_infoは環境構成比較から外す。manager/factoryは全キー比較。
    return {key: config[key] for key in ('manager', 'factory')}


def components(common_rows, detail_rows, model_names):
    receipts = {}
    for row in detail_rows:
        if row['kind'] != 'component_reward' or row['model'] not in model_names or row['ordered_replay_equal'] is not True:
            raise ValueError('invalid component receipt')
        key = (row['time'], row['agent'], row['model'])
        if key in receipts:
            raise ValueError('duplicate component receipt')
        with localcontext() as ctx:
            ctx.prec = 80
            total = sum((Decimal(v) for v in row['terms'].values()), Decimal(0))
            rounding, bound = Decimal(row['arithmetic_rounding']), Decimal(row['rounding_bound'])
            value = Decimal.from_float(float(row['reward']))
            scale, operations = row['arithmetic_scale'], row['arithmetic_operations']
            if not math.isfinite(scale) or scale < 1 or type(operations) is not int or operations < 0:
                raise ValueError('invalid arithmetic scale/count')
            expected_bound = Decimal.from_float(math.ulp(scale)) * max(1, operations) * 16
            if bound != expected_bound or not all(x.is_finite() for x in [total, rounding, bound, value]) or abs(rounding) > bound or total + rounding != value:
                raise ValueError('component reconstruction differs')
        receipts[key] = row
    observed = 0
    for frame, row in enumerate(common_rows):
        if row['kind'] != 'reward_step' or row['frame'] != frame:
            raise ValueError('reward frame gap')
        for agent in row['agents']:
            if list(agent['callbacks']) != model_names and set(agent['callbacks']) != set(model_names):
                raise ValueError('callback coverage differs')
            value = 0.
            for model in model_names:
                part = agent['callbacks'][model]
                receipt = receipts.get((row['time'], agent['agent'], model))
                if receipt is None or receipt['reward'] != part:
                    raise ValueError('missing or incorrect component for returned reward')
                value += part
                observed += 1
            if value != agent['reward'] or not math.isfinite(value):
                raise ValueError('Manager callback aggregation differs')
    if not observed:
        raise ValueError('empty reward evidence')
    return observed


def verify_pair(left, right, runtime, binding):
    left, right = Path(left), Path(right)
    sys.path.insert(0, str(Path(runtime).resolve()))
    from check_result import check_result
    from behavior_check import equal_stream
    from check_block import stream
    meta, reward_meta = [read(p / 'metrics.json') for p in (left, right)], [read(p / 'reward_metrics.json') for p in (left, right)]
    cards = [read(p / 'card.json') for p in (left, right)]
    if any(meta[i]['card'] != cards[i] or cards[i]['seed'] != binding['seed'] or cards[i]['variant'] != 'C0'
           or cards[i]['stage'] != 'reward_diagnostic' or cards[i]['opponent'] not in ('H4', 'FrozenL50') for i in range(2)):
        raise ValueError('unbound or modified D0 card')
    if [c['mode'] for c in cards] != ['baseline', 'detail'] or any(
        cards[0][k] != cards[1][k] for k in ('block_id', 'seed', 'opponent', 'color', 'variant', 'stage')):
        raise ValueError('mismatched pair')
    for i, root in enumerate((left, right)):
        check_result(root, cards[i])
        if not meta[i]['completed'] or meta[i]['failure'] or meta[i]['pending_deploy_records'] or meta[i]['live_nr1']:
            raise ValueError('incomplete or modified execution')
        if not reward_meta[i]['completed'] or reward_meta[i]['failure'] or reward_meta[i]['mode'] != cards[i]['mode']:
            raise ValueError('failed reward instrumentation')
        if reward_meta[i]['binding_sha256'] != binding['_file_sha256']:
            raise ValueError('reward binding mismatch')
        if reward_meta[i]['native_class_substitution'] != (i == 1) or reward_meta[i]['active_R0_in_both_modes'] is not True:
            raise ValueError('wrong instrumentation mode or inactive R0')
        for item in meta[i]['streams']:
            stream(root / item['file'], item)
        trace, truth = read(root / 'trace_manifest.json'), read(root / 'truth_manifest.json')
        if not trace['completed'] or not truth['completed']:
            raise ValueError('incomplete physical evidence')
        stream(root / 'trace.jsonl.gz', dict(frames=trace['frames'], bytes=trace['uncompressed_bytes'], sha256=trace['trace_sha256']))
        stream(root / 'truth_events.jsonl.gz', truth['events'])
        config = read(root / 'initial_config.json')
        if config['manager']['Rewards'] != binding['active_order']:
            raise ValueError('active R0 callback list differs')
        raw_config = json.dumps({k: config[k] for k in ('manager', 'factory')}, ensure_ascii=False,
                                sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        if hashlib.sha256(raw_config).hexdigest() != trace['config_sha256']:
            raise ValueError('initial config is inconsistent with trace manifest')
        with gzip.open(root / 'common.jsonl.gz', 'rt') as f:
            calls = [json.loads(line) for line in f]
        if any(row['kind'] in ('invalid_nn', 'policy_failure') for row in calls):
            raise ValueError('invalid policy evidence')
        forwards = [r for r in calls if r['kind'] == 'policy' and r['policy_kind'] == 'L50' and not r['done']]
        if not forwards or any(not r['forward']['valid'] or r['forward']['hidden_elements'] != 512
                               or sum(r['forward']['counts'].values()) != 37 for r in forwards):
            raise ValueError('missing full NN/hidden evidence')
        colors = {cards[i]['color']} if cards[i]['opponent'] == 'H4' else {'Red', 'Blue'}
        for color in colors:
            if sum(bool(r['cold_model']) for r in forwards if r['agent'].startswith(color)) != 1:
                raise ValueError('cold model load count differs; warmup/reload not allowed')
    for key in ('python_version', 'python_executable', 'cpu_identity', 'cpu_affinity', 'worker_session', 'torch_config',
                'torch_threads', 'torch_interop_threads', 'deterministic_algorithms', 'initial_rng', 'final_rng', 'projection_sha256'):
        if meta[0][key] != meta[1][key]:
            raise ValueError('same CPU/runtime/RNG/projection mismatch: ' + key)
    config = [normalized_config(read(p / 'initial_config.json'), i == 1, binding['reward_models']) for i, p in enumerate((left, right))]
    if config[0] != config[1]:
        raise ValueError('environment config differs beyond allowed class names')
    exact = {name: equal_stream(left, right, name) for name in ['common.jsonl.gz', 'trace.jsonl.gz', 'truth_events.jsonl.gz']}
    rows = []
    for root, metrics in zip((left, right), reward_meta):
        values = {item['file']: checked_stream(root, item) for item in metrics['streams']}
        trace = read(root / 'trace_manifest.json')
        reward_frames = values['reward_common.jsonl.gz']
        if len(reward_frames) != metrics['frames'] or len(reward_frames) != trace['steps']:
            raise ValueError('missing/extra returned reward frame')
        with gzip.open(root / 'trace.jsonl.gz', 'rt') as f:
            physical = (row for row in map(json.loads, f) if row['kind'] == 'step')
            for reward, frame in zip_longest(reward_frames, physical):
                if reward is None or frame is None or reward['time'] != frame['state']['time']:
                    raise ValueError('reward frame does not match physical step time')
        rows.append(values)
    if rows[0]['reward_common.jsonl.gz'] != rows[1]['reward_common.jsonl.gz'] or not rows[0]['reward_common.jsonl.gz']:
        raise ValueError('returned reward trajectory differs')
    if rows[0]['reward_components.jsonl.gz'] or reward_meta[0]['component_receipts'] != 0:
        raise ValueError('baseline contains detail instrumentation')
    if reward_meta[1]['component_receipts'] != len(rows[1]['reward_components.jsonl.gz']):
        raise ValueError('component receipt count differs')
    compared = components(rows[1]['reward_common.jsonl.gz'], rows[1]['reward_components.jsonl.gz'],
                          [entry['model'] for entry in binding['active_order']])
    results = [read(p / '0/validation_results.json') for p in (left, right)]
    # finishedTimeは壁時計。実時間は保持し、終局挙動の一致比較だけから除く。
    wall_times = []
    for result in results:
        detail, = result['details'].values()
        wall = detail.pop('finishedTime')
        if not math.isfinite(wall) or wall < 0:
            raise ValueError('invalid finished wall time')
        wall_times.append(wall)
    if results[0] != results[1]:
        raise ValueError('terminal result differs')
    return dict(status='passed', exact_stream_rows=exact, returned_reward_rows=len(rows[0]['reward_common.jsonl.gz']),
                component_outputs_checked=compared, same_cpu_rng_config=True, final_results_equal=True,
                performance_samples_added=0, tolerance_for_nn_or_behavior=0, finished_wall_seconds=wall_times,
                legacy_upper_bounds_preserved=[m['conservative_team_seconds'] for m in meta],
                evidence_sha256={str(p / name): sha(p / name) for p in (left, right)
                                 for name in ('metrics.json', 'reward_metrics.json', 'initial_config.json', 'card.json', '0/validation_results.json')})


if __name__ == '__main__':
    left, right, runtime, bindingfile, outfile = sys.argv[1:]
    binding = read(bindingfile)
    binding['_file_sha256'] = sha(bindingfile)
    Path(outfile).write_text(json.dumps(verify_pair(left, right, runtime, binding), ensure_ascii=False, indent=2) + '\n')
