"""事前設計のカード生成と件数・順序検査のみ。対戦・通信機能なし。"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    spec = json.loads((HERE / 'comparison_spec.json').read_text())
    # 前半・後半それぞれ3順序で各者の実行位置を一巡する。
    orders = [('C0', 'R0', 'R1'), ('R0', 'R1', 'C0'), ('R1', 'C0', 'R0'),
              ('C0', 'R1', 'R0'), ('R1', 'R0', 'C0'), ('R0', 'C0', 'R1')]
    rows = []
    for stage in ['exploration', 'confirmation']:
        for idx, seed in enumerate(spec['seeds'][stage]):
            opponents = spec['primary_opponents'] + spec['heldout_opponents']
            if idx < (5 if stage == 'exploration' else 10):
                opponents += ['BenchMark']
            for oi, opponent in enumerate(opponents):
                for ci, color in enumerate(spec['colors']):
                    order = orders[(idx + ((oi * 2 + ci) % 2) * 3) % 6]
                    block = f'{stage}_{seed}_{opponent}_{color}'
                    for position, variant in enumerate(order, 1):
                        rows.append(dict(stage=stage, seed=seed, opponent=opponent, color=color,
                                         variant=variant, block=block, position=position))
    assert Counter(r['stage'] for r in rows) == {'exploration': 510, 'confirmation': 1260}
    assert len({(r['seed'], r['opponent'], r['color'], r['variant']) for r in rows}) == 1770
    positions = defaultdict(Counter)
    for row in rows:
        positions[row['stage'], row['opponent'], row['color'], row['variant']][row['position']] += 1
    for counts in positions.values():
        assert max(counts.get(i, 0) for i in [1, 2, 3]) - min(counts.get(i, 0) for i in [1, 2, 3]) <= 1
    with (HERE / 'cards.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print('1770カード・重複0・各相手/陣営/候補の実行位置数差1以内。実行0。')


if __name__ == '__main__':
    main()
