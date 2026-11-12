"""公開結果2原票の回収・集計。stdlibのみ。対戦・投稿・ネットワークなし。"""
import csv
import hashlib
import json
import shutil
import zipfile
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = ('learnerr0_v120_20261111_ready', 'learnerr0_e30_20261105_ready')
R0_SHA = '62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def semantic(match):
    value = json.loads(json.dumps(match))
    value['detail'].pop('finishedTime', None)
    return json.dumps(value, sort_keys=True)


def main():
    (HERE / 'recovered').mkdir(exist_ok=True)
    summaries, rows, raw = {}, [], {}
    for name in NAMES:
        source = Path.home() / 'Downloads' / (name + '.txt')
        target = HERE / 'recovered' / source.name
        if target.exists():
            assert source.read_bytes() == target.read_bytes(), 'refuse original overwrite'
        else:
            shutil.copy2(source, target)
        data = json.loads(target.read_bytes(), parse_float=Decimal)
        raw[name] = json.loads(target.read_bytes())
        header, matches = data[0], data[1:]
        scores, losses = [], []
        for index, match in enumerate(matches, 1):
            own, detail = match['own'], match['detail']
            assert own in ('Red', 'Blue') and match['result'] in ('Win', 'Lose', 'Draw')
            assert type(detail['error']) is bool
            score = Decimal(detail['scores'][own])
            assert score.is_finite() and abs(sum(detail['scores'].values()) - 1) < Decimal('1e-12')
            opposite = 'Blue' if own == 'Red' else 'Red'
            row = dict(submission_name=name, index=index, own=own, result=match['result'],
                       own_score=str(score), own_alives=str(detail['numAlives'][own]),
                       opponent_alives=str(detail['numAlives'][opposite]), end_reason=detail['endReason'],
                       step_count=detail['step_count'], wall_seconds=str(detail['finishedTime']), error=detail['error'])
            rows.append(row)
            if not detail['error']:
                scores.append(score)
                if match['result'] == 'Lose':
                    losses.append(row)
        with localcontext() as c:
            c.prec = 60
            mean = sum(scores) / len(scores)
            se = (sum((v - mean)**2 for v in scores) / (len(scores)-1) / len(scores)).sqrt()
        summaries[name] = dict(
            source=dict(path=str(source), saved=str(target.relative_to(HERE)), bytes=target.stat().st_size,
                        sha256=digest(target), downloaded_modified=datetime.fromtimestamp(target.stat().st_mtime, timezone.utc).isoformat()),
            public_rating=str(header['score']), header_record=header['record'],
            header_total=sum(header['record'].values()), detail_count=len(matches),
            detail_record=dict(Counter(m['result'] for m in matches)),
            detail_errors=sum(m['detail']['error'] for m in matches),
            sides={color: dict(Counter(m['result'] for m in matches if m['own'] == color)) for color in ('Red', 'Blue')},
            descriptive_mean_score=str(mean), descriptive_SE=str(se),
            end_reasons=dict(Counter(m['detail']['endReason'] for m in matches)),
            loss_own_alives=dict(Counter(r['own_alives'] for r in losses)),
            losses_with_at_least_3_own_alive=sum(Decimal(r['own_alives']) >= 3 for r in losses),
            header_and_details_same_population=False,
            server_submission_ID_ZIP_SHA_opponents_seeds_environment_and_match_dates_verified=False,
            new_controlled_performance_samples=0)
    with (HERE / 'matches.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    bindings = []
    paths = [ROOT / 'submissions' / (n + '.zip') for n in NAMES]
    paths += [ROOT/'submissions/learnerr0_v120_20261112_ready.zip', Path.home()/'Desktop/learnerr0_v120_20261111_ready.zip', Path.home()/'Desktop/learnerr0_v120_20261112_ready.zip']
    for path in paths:
        assert digest(path) == R0_SHA and path.stat().st_size == 4538975
        with zipfile.ZipFile(path) as z:
            assert len(z.namelist()) == 13 and z.testzip() is None
            assert all('/' not in n for n in z.namelist())
        bindings.append(dict(path=str(path), bytes=path.stat().st_size, sha256=digest(path)))
    save('summary.json', dict(at=datetime.now(timezone.utc).isoformat(), submissions=summaries,
                             aggregate_used_as_independent_samples=False))
    save('local_zip_binding.json', dict(status='five_local_R0_ZIPs_exact_bytes_equal', files=bindings,
                                      server_ZIP_identity_verified=False, SHA=R0_SHA))
    a, b = (summaries[n] for n in NAMES)
    save('comparison.json', dict(
        rating_difference_1111_minus_1105=str(Decimal(a['public_rating'])-Decimal(b['public_rating'])),
        reference_user_report_1105='1654.8624489140252',
        reference_user_report_raw_not_available=True,
        difference_1105_from_user_report_reference_only=str(Decimal(b['public_rating'])-Decimal('1654.8624489140252')),
        common_semantic_detail_rows_ignoring_wall_time=sum(semantic(m) in {semantic(n) for n in raw[NAMES[1]][1:]} for m in raw[NAMES[0]][1:]),
        local_ZIP_bytes_equal=True, paired_comparison=False, independent_sample_count_verified=False,
        rating_delta_is_not_code_effect=True, yesterday_identification='user request and filename 20261111 only; actual match dates absent'))
    print(json.dumps({n: {k:s[k] for k in ('public_rating','detail_record','detail_errors','losses_with_at_least_3_own_alive')} for n,s in summaries.items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()
