"""D0詳細原票の配賦済み報酬を項目別CSVへ集計。割引前の記述値のみ。"""
import argparse
from collections import defaultdict
import csv
from decimal import Decimal, localcontext
import json
from pathlib import Path

from verify_neutrality import checked_stream, components, read


def summarize(root, output):
    root, output = Path(root), Path(output)
    metadata = read(root / 'reward_metrics.json')
    if not metadata['completed'] or metadata['failure'] or metadata['mode'] != 'detail':
        raise ValueError('only completed detail outputs may be summarized')
    streams = {entry['file']: checked_stream(root, entry) for entry in metadata['streams']}
    models = ['MyReward01-1', 'MyRewardSample01', 'MyReward02']
    checked = components(streams['reward_common.jsonl.gz'], streams['reward_components.jsonl.gz'], models)
    totals, counts = defaultdict(Decimal), defaultdict(int)
    with localcontext() as context:
        context.prec = 80
        for row in streams['reward_components.jsonl.gz']:
            for term, value in dict(row['terms'], arithmetic_rounding=row['arithmetic_rounding']).items():
                key = (row['agent'], row['team'], row['model'], term)
                totals[key] += Decimal(value)
                counts[key] += Decimal(value) != 0
    if output.exists():
        raise ValueError('fresh analysis directory required')
    output.mkdir(parents=True)
    with (output / 'terms.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['agent', 'team', 'model', 'term', 'undiscounted_sum', 'nonzero_receipts'])
        for key in sorted(totals):
            writer.writerow([*key, str(totals[key]), counts[key]])
    (output / 'summary.json').write_text(json.dumps(dict(status='passed', component_outputs_checked=checked,
          agent_model_terms=len(totals), training_performance_samples_added=0,
          interpretation='callbackが配賦した割引前の報酬。advantage/学習効果ではない。',
          native_or_model_loads=0), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--match', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    summarize(args.match, args.out)
