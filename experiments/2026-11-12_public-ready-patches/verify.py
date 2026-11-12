"""解析scriptをimportせず、全CSV/Decimal集計/原票/ZIPを別経路で検査。"""
import csv
import hashlib
import json
import math
import statistics
from collections import Counter
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    summary = json.loads((HERE/'summary.json').read_bytes())
    rows = list(csv.DictReader((HERE/'matches.csv').open()))
    count = byte_count = errors = 0
    for name, record in summary['submissions'].items():
        pin = record['source']; path = HERE/pin['saved']; raw = path.read_bytes()
        assert raw == Path(pin['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == pin['sha256'] and len(raw) == pin['bytes']
        count += 1; byte_count += len(raw)
        data = json.loads(raw); decimals = json.loads(raw, parse_float=Decimal)
        assert str(decimals[0]['score']) == record['public_rating'] and data[0]['record'] == record['header_record']
        ms = data[1:]; selected = [r for r in rows if r['submission_name'] == name]
        assert len(ms) == len(selected) == record['detail_count']
        assert dict(Counter(m['result'] for m in ms)) == record['detail_record']
        scores = [m['detail']['scores'][m['own']] for m in ms if not m['detail']['error']]
        assert math.isclose(statistics.mean(scores), float(record['descriptive_mean_score']), abs_tol=1e-14)
        assert math.isclose(statistics.stdev(scores)/math.sqrt(len(scores)), float(record['descriptive_SE']), abs_tol=1e-14)
        for i, (row, m) in enumerate(zip(selected, ms), 1):
            d = m['detail']; own = m['own']; other = 'Blue' if own == 'Red' else 'Red'
            assert int(row['index']) == i and row['own'] == own and row['result'] == m['result']
            for key, value in [('own_score', d['scores'][own]), ('own_alives', d['numAlives'][own]), ('opponent_alives', d['numAlives'][other]), ('wall_seconds', d['finishedTime'])]:
                assert float(row[key]) == value
            assert row['end_reason'] == d['endReason'] and int(row['step_count']) == d['step_count']
            assert row['error'] == str(d['error'])
        assert sum(m['detail']['error'] for m in ms) == record['detail_errors']
        errors += sum(m['detail']['error'] for m in ms)
        losses = [m for m in ms if m['result'] == 'Lose' and not m['detail']['error']]
        assert sum(m['detail']['numAlives'][m['own']] >= 3 for m in losses) == record['losses_with_at_least_3_own_alive']
    z = json.loads((HERE/'local_zip_binding.json').read_bytes())
    reference = None
    for p in z['files']:
        raw = Path(p['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == p['sha256'] == z['SHA'] and len(raw) == p['bytes']
        if reference is None: reference = raw
        assert raw == reference
    compare = json.loads((HERE/'comparison.json').read_bytes()); d = summary['submissions']
    assert Decimal(compare['rating_difference_1111_minus_1105']) == Decimal(d['learnerr0_v120_20261111_ready']['public_rating'])-Decimal(d['learnerr0_e30_20261105_ready']['public_rating'])
    result = dict(status='all_raw_CSV_statistics_and_five_local_ZIPs_passed', raw_files=count,
                  raw_bytes=byte_count, detail_rows=len(rows), detail_errors=errors, new_controlled_samples=0,
                  server_identity_or_match_independence_claimed=False)
    (HERE/'verification.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
