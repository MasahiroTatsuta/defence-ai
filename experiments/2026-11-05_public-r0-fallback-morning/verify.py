"""解析をimportせず原票・全CSV行・前回原本・既存ZIPを独立照合。"""
import csv
import hashlib
import json
import math
import statistics
import zipfile
from collections import Counter
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = HERE.parent / '2026-11-05_public-r0-fallback-recovery'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


def semantic(row):
    copy = json.loads(json.dumps(row))
    copy['detail'].pop('finishedTime', None)
    return json.dumps(copy, sort_keys=True)


def main():
    summary = read(HERE / 'summary.json')
    pin = summary['source']
    path = HERE / pin['saved']
    assert path.read_bytes() == Path(pin['path']).read_bytes()
    assert digest(path) == pin['sha256'] and path.stat().st_size == pin['bytes']
    data = read(path)
    decimal = json.loads(path.read_bytes(), parse_float=Decimal)
    assert str(decimal[0]['score']) == summary['public_rating']
    assert data[0]['record'] == summary['header_record']
    assert sum(data[0]['record'].values()) == summary['header_record_total']
    matches = data[1:]
    rows = list(csv.DictReader((HERE / 'matches.csv').open()))
    assert len(matches) == len(rows) == summary['detail_count']
    assert dict(Counter(m['result'] for m in matches)) == summary['detail_record']
    scores = [m['detail']['scores'][m['own']] for m in matches]
    assert math.isclose(statistics.mean(scores), float(summary['mean_own_score']), abs_tol=1e-14)
    assert math.isclose(statistics.stdev(scores)/math.sqrt(len(scores)), float(summary['descriptive_se']), abs_tol=1e-14)
    for i, (row, match) in enumerate(zip(rows, matches), 1):
        own, detail = match['own'], match['detail']
        assert int(row['index']) == i and row['own'] == own and row['result'] == match['result']
        assert float(row['own_score']) == detail['scores'][own]
        assert float(row['own_alives']) == detail['numAlives'][own]
        assert float(row['opponent_alives']) == detail['numAlives']['Blue' if own == 'Red' else 'Red']
        assert row['end_reason'] == detail['endReason'] and int(row['step_count']) == detail['step_count']
        assert float(row['finished_time']) == detail['finishedTime'] and row['error'] == str(detail['error'])
    assert sum(m['detail']['error'] for m in matches) == summary['detail_errors']
    assert dict(Counter(m['detail']['endReason'] for m in matches)) == summary['end_reasons']
    assert dict(Counter(str(m['detail']['numAlives'][m['own']]) for m in matches if m['result']=='Lose')) == summary['loss_own_alives']
    for side in ('Red', 'Blue'):
        assert dict(Counter(m['result'] for m in matches if m['own']==side)) == summary['sides'][side]
    previous = read(OLD / 'summary.json')
    old_source = previous['source']
    old_path = OLD / old_source['saved']
    assert digest(old_path) == old_source['sha256'] and old_path.stat().st_size == old_source['bytes']
    old_matches = read(old_path)[1:]
    save('comparison.json', dict(previous_reference=str(OLD.relative_to(ROOT)),
         previous_public_rating=previous['public_rating'],
         rating_difference_reference_only=str(Decimal(summary['public_rating'])-Decimal(previous['public_rating'])),
         same_filename=Path(pin['path']).name==Path(old_source['path']).name,
         same_submission_verified=False,
         header_count_difference_reference_only={k:summary['header_record'][k]-previous['header_record'][k] for k in summary['header_record']},
         header_delta_not_certified_as_new_match_count=True,
         same_semantic_detail_rows=sum(semantic(m) in {semantic(old) for old in old_matches} for m in matches),
         independent_new_match_count_verified=False))
    receipt_path=ROOT/'experiments/2026-11-02_pmix-gpu2-release/r0_fallback_receipt.json'
    receipt=read(receipt_path)
    paths=[Path(receipt[key]) for key in ('source','submission_copy','desktop_copy')]
    for local in paths:
        assert digest(local)==receipt['sha256'] and local.stat().st_size==receipt['bytes']
    assert all(local.read_bytes()==paths[0].read_bytes() for local in paths)
    with zipfile.ZipFile(paths[1]) as archive:
        assert len(archive.namelist())==13 and archive.testzip() is None
        assert {name:hashlib.sha256(archive.read(name)).hexdigest() for name in archive.namelist()}==receipt['members_sha256']
    save('local_zip_binding.json',dict(status='passed',receipt=str(receipt_path.relative_to(ROOT)),
         receipt_sha256=digest(receipt_path),sha256=receipt['sha256'],bytes=receipt['bytes'],
         old_ready_and_fallback_and_desktop_exact_bytes_equal=True,server_zip_identity_verified=False))
    report=dict(status='passed',new_raw_files=1,new_raw_bytes=pin['bytes'],detail_count=len(matches),
                detail_errors=summary['detail_errors'],downloads_match=True,old_raw_unchanged=True,
                decimal_float_and_all_csv_rows_match=True,existing_fallback_zip_crc_sha_and_desktop_verified=True,
                header_detail_same_population_verified=False,controlled_performance_samples_added=0)
    save('verification.json',report)
    print(json.dumps(report,ensure_ascii=False))


if __name__ == '__main__':
    main()
