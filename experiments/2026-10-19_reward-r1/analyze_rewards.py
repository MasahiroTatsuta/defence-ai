"""凍結D0の全原票SHA検査と、返却された系列だけの項目別割引和。stdlib専用。"""
from collections import defaultdict
import csv
from decimal import Decimal, localcontext
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STAGES = [ROOT / 'experiments' / name for name in (
    '2026-10-19_reward-probe-kaggle-retry2', '2026-10-19_reward-probe-remaining')]
PROBE = STAGES[1] / 'probe'
# 同名prepare.py等を持つ凍結probeで、呼出元のmodule探索順を変えない。
_spec = importlib.util.spec_from_file_location('reward_d0_verified_neutrality', PROBE / 'verify_neutrality.py')
_verifier = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_verifier)
checked_stream, components = _verifier.checked_stream, _verifier.components

MODELS = ['MyReward01-1', 'MyRewardSample01', 'MyReward02']
GAMMA = Decimal('0.997')


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def category(model, term):
    if term == 'arithmetic_rounding':
        return 'rounding'
    if model == 'MyReward01-1':
        return term
    for label, token in [('alive', 'self.pAlive'), ('detect', 'self.pDetect'),
                         ('line', 'self.pLine'), ('bite', 'self.pBite'),
                         ('memory_track', 'self.pMemT'), ('being_hit', 'self.pHitE'),
                         ('shoot_down', 'self.pHit_head'), ('avoid', 'self.pAvoid'),
                         ('out', 'self.pOut'), ('energy', 'self.pEnergy'), ('motion', 'self.pVel')]:
        if token in term:
            return label
    raise ValueError('unclassified reward term: ' + term)


def verify_archive(stage):
    job = stage / 'job01'
    report, audit = read(job / 'recovery_report.json'), read(job / 'saved_version_audit.json')
    inventory = job / 'recovered/inventory.json'
    if (report['status'] != 'api_and_all_files_verified' or report['observer_neutral'] is not True
            or audit['status'] != 'passed' or audit['kaggle_saved_version_metadata_verified'] is not True
            or sha(inventory) != report['archive_inventory_sha256']
            or sha(job / 'saved_version_audit.json') != report['audit_sha256']):
        raise ValueError('unverified source stage')
    count = size = 0
    for name, receipt in read(inventory).items():
        path = (job / 'recovered' / name).resolve()
        if not path.is_relative_to((job / 'recovered').resolve()):
            raise ValueError('unsafe inventory path')
        if path.stat().st_size != receipt['bytes'] or sha(path) != receipt['sha256']:
            raise ValueError('changed raw archive: ' + name)
        count += 1
        size += receipt['bytes']
    return Path(report['run_root']) / 'run', dict(stage=stage.name, files=count, bytes=size,
        inventory_sha256=sha(inventory), audit_sha256=sha(job / 'saved_version_audit.json'))


def analyze_match(match):
    card, meta = read(match / 'card.json'), read(match / 'reward_metrics.json')
    if card['mode'] != 'detail' or card['seed'] != 26110100 or not meta['completed'] or meta['failure']:
        raise ValueError('wrong/incomplete diagnostic match')
    streams = {r['file']: checked_stream(match, r) for r in meta['streams']}
    common, details = streams['reward_common.jsonl.gz'], streams['reward_components.jsonl.gz']
    checked = components(common, details, MODELS)
    receipts = {(r['time'], r['agent'], r['model']): r for r in details}
    consumed = set()
    steps, totals, term_totals = defaultdict(int), {}, defaultdict(lambda: [Decimal(0), Decimal(0), 0])
    with localcontext() as context:
        context.prec = 100
        for frame in common:
            for agent in frame['agents']:
                name = agent['agent']
                if name not in totals:
                    totals[name] = dict(team=name.split('_')[0], steps=0, undiscounted=Decimal(0),
                                        discounted_G0=Decimal(0), manager_rounding=Decimal(0))
                weight = GAMMA ** steps[name]
                steps[name] += 1
                total = Decimal.from_float(agent['reward'])
                summed_callbacks = sum((Decimal.from_float(agent['callbacks'][m]) for m in MODELS), Decimal(0))
                totals[name]['undiscounted'] += total
                totals[name]['discounted_G0'] += weight * total
                totals[name]['manager_rounding'] += total - summed_callbacks
                totals[name]['steps'] += 1
                for model in MODELS:
                    key = (frame['time'], name, model)
                    if key in consumed:
                        raise ValueError('duplicate delivery')
                    consumed.add(key)
                    row = receipts[key]
                    for term, value in dict(row['terms'], arithmetic_rounding=row['arithmetic_rounding']).items():
                        value = Decimal(value)
                        entry = term_totals[(name, totals[name]['team'], model, category(model, term), term)]
                        entry[0] += value
                        entry[1] += value * weight
                        entry[2] += value != 0
                entry = term_totals[(name, totals[name]['team'], 'Manager', 'rounding', 'callback_addition_rounding')]
                entry[0] += total - summed_callbacks
                entry[1] += weight * (total - summed_callbacks)
        # 非返却callbackはG0に入れない。存在すれば別に件数と総量を残す。
        unused = [r for k, r in receipts.items() if k not in consumed]
        unused_total = sum((Decimal.from_float(r['reward']) for r in unused), Decimal(0))
        for name, agent in totals.items():
            for index, field in [(0, 'undiscounted'), (1, 'discounted_G0')]:
                rebuilt = sum((v[index] for k, v in term_totals.items() if k[0] == name), Decimal(0))
                # Decimal計算の最後の100桁丸めだけを許容。NN/挙動検査の許容差とは別。
                if abs(rebuilt - agent[field]) > Decimal('1e-85'):
                    raise ValueError('aggregate reconstruction failed')
    result = read(match / '0/validation_results.json')
    if result['status'] != 'success' or len(result['details']) != 1:
        raise ValueError('invalid result')
    detail = next(iter(result['details'].values()))
    if detail['error'] or result['own'] != card['color'] or sum(result[k] for k in ('win', 'loss', 'draw')) != 1:
        raise ValueError('failed or ambiguous result')
    outcome = next(k for k in ('win', 'loss', 'draw') if result[k] == 1)
    agent_rows = [dict(block=card['block_id'], opponent=card['opponent'], focal_color=card['color'],
                       agent=name, focal=value['team'] == card['color'],
                       **{k: str(v) if isinstance(v, Decimal) else v for k, v in value.items()})
                  for name, value in sorted(totals.items())]
    term_rows = [dict(block=card['block_id'], agent=k[0], team=k[1], model=k[2], category=k[3], term=k[4],
                      undiscounted=str(v[0]), discounted_G0=str(v[1]), nonzero_receipts=v[2])
                 for k, v in sorted(term_totals.items())]
    focal = [v for v in agent_rows if v['focal']]
    if len(focal) != 4:
        raise ValueError('expected four focal learner agents')
    cats = defaultdict(Decimal)
    for row in term_rows:
        if row['team'] == card['color']:
            cats[row['category']] += Decimal(row['undiscounted']) / 4
    summary = dict(block=card['block_id'], opponent=card['opponent'], color=card['color'], outcome=outcome,
        scores=detail['scores'], numAlives=detail['numAlives'], endReason=detail['endReason'],
        focal_agent_mean_reward=str(sum((Decimal(v['undiscounted']) for v in focal), Decimal(0)) / 4),
        focal_agent_mean_G0=str(sum((Decimal(v['discounted_G0']) for v in focal), Decimal(0)) / 4),
        focal_agent_mean_categories={k: str(v) for k, v in sorted(cats.items())},
        component_receipts=checked, delivered_components=len(consumed),
        undelivered_components=len(unused), undelivered_reward_sum=str(unused_total),
        result_sha256=sha(match / '0/validation_results.json'))
    return summary, agent_rows, term_rows


def main(output=None):
    output = Path(output or HERE / 'analysis')
    if output.exists():
        raise ValueError('fresh output directory required')
    binding = read(PROBE / 'binding.json')
    for name, expected in binding['python_sources'].items():
        source = ROOT / 'simulator/sample/modules/r8_contest_sample/r8_contest_sample' / (name + '.py')
        if sha(source) != expected:
            raise ValueError('reward source differs from the measured version')
    summaries, agents, terms, sources = [], [], [], []
    for stage in STAGES:
        run, source = verify_archive(stage)
        sources.append(source)
        for match in sorted(run.glob('*_detail')):
            summary, ar, tr = analyze_match(match)
            summaries.append(summary)
            agents.extend(ar)
            terms.extend(tr)
    if len(summaries) != 4 or sum(s['component_receipts'] for s in summaries) != 25125:
        raise ValueError('incomplete four-condition analysis')
    output.mkdir(parents=True)
    for name, rows in [('agents', agents), ('terms', terms)]:
        with (output / (name + '.csv')).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    save(output / 'summary.json', dict(status='passed', gamma=str(GAMMA), sources=sources, matches=summaries,
        interpretation='G0は各agentへ実際に返された報酬の順序を1stepとして割引。学習batchのTD/UPGO/advantageではない。死亡後の欠損を0補完しない。',
        independent_seeds=1, performance_samples_added=0, native_model_loads=0,
        analyzer_sha256=sha(__file__), component_verifier_sha256=sha(PROBE / 'verify_neutrality.py'),
        reward_source_sha256=binding['python_sources'], reward_binding_sha256=sha(PROBE / 'binding.json')))
    for summary in summaries:
        print(summary['block'], summary['outcome'], 'mean reward', summary['focal_agent_mean_reward'],
              'G0', summary['focal_agent_mean_G0'], 'unused', summary['undelivered_components'])


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
