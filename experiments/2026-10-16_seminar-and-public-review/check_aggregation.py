"""集約増分が赤青2戦の平均で説明できるか全120対応を調べる。対応自体は推定しない。"""
from collections import Counter
from decimal import Decimal
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = dict(H4='h4_20261013_candidate', L50='learner50_20261014_candidate')


def read(path):
    return json.loads(path.read_bytes(), parse_float=Decimal)


def classify(score):
    return 'win' if score > Decimal('.5') else 'loss' if score < Decimal('.5') else 'draw'


def main():
    reports = []
    for agent, name in NAMES.items():
        previous = read(ROOT/f'experiments/2026-10-15_public-batch-2100-recovery/recovered/{name}.txt')
        for batch in ('0600', '1500', '2100'):
            path = (ROOT/f'experiments/2026-10-16_public-batch-0600-recovery/recovered/{name}.txt'
                    if batch == '0600' else HERE/f'public/{batch}/recovered/20261016_{batch}_{name}.txt')
            data = read(path)
            delta = {k: data[0]['record'][k]-previous[0]['record'][k] for k in data[0]['record']}
            red = [(i, m) for i, m in enumerate(data[1:], 1) if m['own'] == 'Red']
            blue = [(i, m) for i, m in enumerate(data[1:], 1) if m['own'] == 'Blue']
            assert len(red) == len(blue) == 5
            compatible = 0
            distribution = Counter()
            invalid = any(m['detail']['error'] or m['result'] == 'NoContest' for m in data[1:])
            if not invalid:
                for perm in itertools.permutations(blue):
                    counts = Counter(classify((r['detail']['scores']['Red']+b['detail']['scores']['Blue'])/2)
                                     for (_, r), (_, b) in zip(red, perm))
                    result = {k: counts[k] for k in ('win', 'loss', 'draw', 'nocontest')}
                    distribution[tuple(result.values())] += 1
                    compatible += result == delta
            reports.append(dict(batch=batch, agent=agent, header_increment=delta,
                candidate_pairings=0 if invalid else 120,
                skipped_for_invalid_detail=invalid, compatible_pairings=compatible,
                possible_pair_outcomes=[dict(zip(('win', 'loss', 'draw', 'nocontest'), key), pairings=n)
                                        for key, n in sorted(distribution.items())],
                matched_pair_ids_known=False))
            previous = data
    result = dict(hypothesis='5 Red + 5 Blue details -> 5 cards; classify each card by mean own score',
                  reports=reports, conclusion='compatibility only; no pair IDs or server aggregation specification',
                  server_bug_established=False)
    (HERE/'public/aggregation_hypotheses.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps([dict(batch=r['batch'], agent=r['agent'], compatible=r['compatible_pairings'],
                           tested=r['candidate_pairings']) for r in reports]))


if __name__ == '__main__':
    main()
