"""R1（オフライン微調整）の学習データ台帳。新しい対戦0、既存の受理済み原票だけを読む（experiments/2026-11-21_gpu-retrain/design.md 1章）。

各実験の accepted/*.json（Host独立検査に合格したjob）が指す出力の evidence_inventory.json で、使う原票
（calls.jsonl.xz・s1_legal.jsonl.xz・check.json・card.json）のSHAを照合する。そのうえで：
- 規則の記録（s1_legal）がある側（SubmissionAgent、自己対戦ではOpponentAgentも。R0のNN＋各案の規則）の手番の行と s1_legal の行が、順序・機体名・NNの行動で1対1に一致すること
- 規則がNNの選択を上書きした成分（turn/pitch/target/shotInterval/shotThreshold）を行ごとに決めること
を確かめ、試合ごとの台帳（index.json.gz）と集計（summary.json）を書く。G1（g1_legalで形式が違う）は使わない。

上書きの決め方（どれか1つでも当てはまれば、その成分はNNの選択が結果に効いていないとして学習の損失から外す）：
- その成分で nn_action と applied_action が違う
- turn：S1の介入（decision.intervenes）、P1/D2の担当（p1.applied）
- target：P1/D2の担当（p1.applied）、W1の温存（w1.applied）、F1の射撃規律（f1.applied）、S2の護衛への射撃（s2_shot.forced）
- pitch：S2の高度保持（s2_altitude.applied）
- shotInterval・shotThreshold：S2の護衛への射撃（s2_shot.forced）
"""
import gzip, hashlib, json, lzma, sys, time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
EXPERIMENTS = ['2026-11-14_s1-native', '2026-11-15_s1-exploration', '2026-11-15_s1-confirmation', '2026-11-15_s1a-zip7',
               '2026-11-17_s2-native', '2026-11-17_s2-exploration', '2026-11-18_f1-native', '2026-11-18_f1-exploration',
               '2026-11-19_p1-exploration', '2026-11-19_p1-confirmation', '2026-11-20_p1-zip7',
               '2026-11-20_w1-exploration', '2026-11-20_w1-confirmation', '2026-11-20_w1-zip7', '2026-11-21_d2-exploration']
COMPONENTS = ('turn', 'pitch', 'target', 'shotInterval', 'shotThreshold')
FILES = ('calls.jsonl.xz', 's1_legal.jsonl.xz', 'check.json', 'card.json')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def unpack_action(a):
    assert a['@'] == 'list' and len(a['items']) == 1 and a['items'][0]['@'] == 'dict'
    return dict(a['items'][0]['items'])


def overridden(r):
    """1行の規則記録から、NNの選択が効いていない成分の集合"""
    nn, ap, d = r['nn_action'], r['applied_action'], r['decision']
    assert set(nn) == set(ap) == set(COMPONENTS), (sorted(nn), sorted(ap))
    out = {k for k in COMPONENTS if nn[k] != ap[k]}
    sub = lambda k: d.get(k) if isinstance(d.get(k), dict) else {}
    if d.get('intervenes'): out.add('turn')
    if sub('p1').get('applied'): out |= {'turn', 'target'}
    if sub('w1').get('applied'): out.add('target')
    if sub('f1').get('applied'): out.add('target')
    if sub('s2_altitude').get('applied'): out.add('pitch')
    if sub('s2_shot').get('forced'): out |= {'target', 'shotInterval', 'shotThreshold'}
    return out


def match(exp, job, out_root, pins, check):
    card = check['card']; d = out_root / 'matches' / card['card_id']
    shas = {}
    for n in FILES:
        rel = f"matches/{card['card_id']}/{n}"; pin = pins[rel]
        assert (d / n).stat().st_size == pin['bytes'] and sha(d / n) == pin['sha256'], rel
        shas[n] = pin['sha256']
    assert json.loads((d / 'check.json').read_text()) == check and json.loads((d / 'card.json').read_text()) == card
    calls = [json.loads(l) for l in lzma.open(d / 'calls.jsonl.xz')]
    legal = [json.loads(l) for l in lzma.open(d / 's1_legal.jsonl.xz')]
    header = calls[0]; assert header['kind'] == 'header'
    assert all(r['kind'] == 'deploy' for r in legal)
    sides = []
    for module in ('SubmissionAgent', 'OpponentAgent'):
        steps = [r for r in calls if r['kind'] == 'step' and r['module'] == module]
        deploy = [r for r in legal if r['module'].split('.')[0] == module]
        if not deploy:
            continue  # 規則の記録が無い側（相手B26/A25、Kaggle側で再現した相手の提出ZIPなど）は使わない
        assert len(deploy) == len(steps) > 0, (card['card_id'], module, len(deploy), len(steps))
        teams = {r['team'] for r in deploy}; assert len(teams) == 1; team = teams.pop()
        assert all(r['neural'] for r in steps)
        rows = []; agents = Counter(); comp = Counter(); s1 = set()
        for i, (c, l) in enumerate(zip(steps, deploy)):
            assert c['agent'] == l['agent'] and unpack_action(c['action']) == l['nn_action'], (card['card_id'], module, i)
            assert l['agent'].startswith(team + '_'), (team, l['agent'])
            ov = overridden(l); s1.add(l['S1'])
            rows.append(sorted(ov)); agents[l['agent']] += 1
            for k in ov: comp[k] += 1
        assert len(s1) == 1
        other = 'Red' if team == 'Blue' else 'Blue'
        sides.append(dict(module=module, team=team, score=check['scores'][team], opponent_score=check['scores'][other],
                          rule_module=bool(s1.pop()), rows=len(steps), agents=dict(agents), overridden_rows=dict(comp), overridden=rows))
    assert sides and sides[0]['module'] == 'SubmissionAgent' and len({s['team'] for s in sides}) == len(sides)
    return dict(experiment=exp, job=job, card=card, end_reason=check['end_reason'], files_sha256=shas,
                factories=[dict(module=f['module'], neural=f['neural']) for f in header['factories']], sides=sides)


def main():
    t0 = time.time(); index = []; per_exp = {}
    for exp in EXPERIMENTS:
        e = ROOT / 'experiments' / exp
        assert (e / 'all_cases_completion.json').exists(), exp
        n0 = len(index)
        for a in sorted((e / 'accepted').glob('*.json')):
            acc = json.loads(a.read_text()); assert acc['status'] == 'all_raw_independently_verified', a
            out = e / acc['output_root'] if not Path(acc['output_root']).is_absolute() else Path(acc['output_root'])  # exploration_2はdir内から再検査したので相対
            pins = json.loads((out / 'evidence_inventory.json').read_text())
            for check in acc['checks']:
                assert check['status'] == 'passed', check['card']['card_id']
                index.append(match(exp, acc['job_id'], out, pins, check))
        per_exp[exp] = len(index) - n0
        print(exp, per_exp[exp], '%.0fs' % (time.time() - t0), flush=True)
    ids = [(m['experiment'], m['card']['card_id']) for m in index]; assert len(ids) == len(set(ids))
    seeds = Counter(m['card']['seed'] for m in index)
    total = Counter(); rows = 0; side_count = Counter()
    for m in index:
        for s in m['sides']:
            rows += s['rows']; total.update(s['overridden_rows']); side_count[s['module']] += 1
    summary = dict(status='inventoried', matches=len(index), per_experiment=per_exp, sides=dict(side_count), rows=rows,
                   overridden_rows=dict(total), overridden_fraction={k: total[k] / rows for k in COMPONENTS},
                   by_variant=dict(Counter(m['card']['variant'] for m in index)), by_opponent=dict(Counter(m['card']['opponent'] for m in index)),
                   end_reason=dict(Counter(m['end_reason'] for m in index)), distinct_seeds=len(seeds),
                   excluded=dict(G1='2026-11-15_g1-exploration（g1_legalで記録の形式が違う、160戦）'),
                   new_matches=0, seconds=round(time.time() - t0, 1))
    with gzip.open(HERE / 'index.json.gz', 'wt') as f:
        json.dump(index, f, separators=(',', ':'))
    summary['index_sha256'] = sha(HERE / 'index.json.gz')
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
