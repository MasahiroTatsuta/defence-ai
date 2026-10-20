"""DownloadsのPublic原票を無変更保存し、stdlibで再集計する。"""
import csv
import hashlib
import json
import math
import shutil
import statistics
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = {'A25': 'a25.txt', 'B26': 'b26.txt'}


def main():
    recovered = HERE / 'recovered'
    recovered.mkdir(exist_ok=True)
    summary = dict(batch_label='2026-10-20監視中回収（原票に日時なし、Downloads更新19:39 JST）',
                   recovered_at_utc=datetime.now(timezone.utc).isoformat(),
                   identity_basis='Downloadsファイル名。提出ID・ZIP SHA・評価対象選択は原票にない',
                   server_environment_verified=False, controlled_performance_samples_added=0,
                   agents={}, sources=[])
    rows = []
    with localcontext() as ctx:
        ctx.prec = 60
        for label, name in NAMES.items():
            src, dst = Path.home() / 'Downloads' / name, recovered / name
            if src.exists():
                if dst.exists():
                    assert src.read_bytes() == dst.read_bytes(), 'refuse raw overwrite'
                else:
                    shutil.copy2(src, dst)
            raw = dst.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            summary['sources'].append(dict(agent=label, source=str(src), saved=str(dst.relative_to(HERE)),
                                           bytes=len(raw), sha256=sha))
            data = json.loads(raw, parse_float=Decimal)
            plain = json.loads(raw)
            assert len(data) == 11
            counts, sides, scores, loss_alives = Counter(), {}, [], Counter()
            for i, match in enumerate(data[1:], 1):
                own, result, detail = match['own'], match['result'], match['detail']
                assert own in ('Red', 'Blue') and result in ('Win', 'Lose', 'Draw')
                assert detail['error'] is False and detail['logs'] == {}
                assert detail['endReason'] in ('ELIMINATION', 'TIMEUP', 'PENALTY')
                score = Decimal(detail['scores'][own])
                assert score.is_finite() and Decimal(0) <= score <= Decimal(1)
                assert abs(sum(map(Decimal, detail['scores'].values())) - 1) < Decimal('1e-12')
                counts[result] += 1
                sides.setdefault(own, Counter())[result] += 1
                scores.append(score)
                if result == 'Lose':
                    loss_alives[str(detail['numAlives'][own])] += 1
                rows.append(dict(agent=label, index=i, own=own, result=result, own_score=str(score),
                                 own_alives=str(detail['numAlives'][own]),
                                 opponent_alives=str(detail['numAlives']['Blue' if own == 'Red' else 'Red']),
                                 step_count=detail['step_count'], finished_time=str(detail['finishedTime']),
                                 end_reason=detail['endReason'], error=False, logs_empty=True))
            mean = sum(scores) / len(scores)
            se = (sum((s - mean) ** 2 for s in scores) / (len(scores) - 1) / len(scores)).sqrt()
            floats = [m['detail']['scores'][m['own']] for m in plain[1:]]
            assert math.isclose(float(mean), statistics.mean(floats), abs_tol=1e-14)
            assert math.isclose(float(se), statistics.stdev(floats) / math.sqrt(len(floats)), abs_tol=1e-14)
            assert dict(counts) == dict(Counter(m['result'] for m in plain[1:]))
            assert all(sum(c.values()) == 5 for c in sides.values()) and len(sides) == 2
            summary['agents'][label] = dict(public_rating=str(data[0]['score']), header_record=data[0]['record'],
                header_record_total=sum(data[0]['record'].values()), detail_count=len(scores),
                detail_record=dict(counts), sides={s: dict(c) for s, c in sides.items()},
                mean_own_score=str(mean), descriptive_se=str(se), errors=0, logs_empty=len(scores),
                loss_own_alives=dict(loss_alives),
                header_detail_same_population_unverified=True)
    summary['A25_minus_B26_rating'] = str(Decimal(summary['agents']['A25']['public_rating']) -
                                            Decimal(summary['agents']['B26']['public_rating']))
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    with (HERE / 'matches.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def compare():
    previous = HERE.parent / '2026-10-19_public-batch-recovery'
    old = json.loads((previous / 'summary.json').read_text())
    new = json.loads((HERE / 'summary.json').read_text())
    report = dict(previous='2026-10-19回収', current='2026-10-20回収、バッチ時刻未確認',
                  agents={}, previous_sources_verified=[], controlled_performance_samples_added=0)
    for entry in old['sources']:
        raw = (previous / entry['saved']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == entry['sha256']
        report['previous_sources_verified'].append(entry['sha256'])
    with localcontext() as ctx:
        ctx.prec = 60
        for label, name in NAMES.items():
            a, b = old['agents'][label], new['agents'][label]
            oldname = next(e['saved'] for e in old['sources'] if e['agent'] == label)
            before = json.loads((previous / oldname).read_bytes())
            after = json.loads((HERE / 'recovered' / name).read_bytes())
            fingerprint = lambda m: json.dumps(m, sort_keys=True, separators=(',', ':'))
            oldset = Counter(map(fingerprint, before[1:]))
            newset = Counter(map(fingerprint, after[1:]))
            delta = {k: b['header_record'][k] - a['header_record'][k] for k in a['header_record']}
            assert all(v >= 0 for v in delta.values())
            report['agents'][label] = dict(
                previous_rating=a['public_rating'], current_rating=b['public_rating'],
                rating_delta=str(Decimal(b['public_rating']) - Decimal(a['public_rating'])),
                previous_detail_record=a['detail_record'], current_detail_record=b['detail_record'],
                previous_mean=a['mean_own_score'], current_mean=b['mean_own_score'],
                descriptive_mean_delta=str(Decimal(b['mean_own_score']) - Decimal(a['mean_own_score'])),
                header_record_delta=delta, header_count_delta=sum(delta.values()),
                exact_content_overlap=sum((oldset & newset).values()),
                end_reasons=dict(Counter(m['detail']['endReason'] for m in after[1:])))
    report['current_A25_minus_B26_rating'] = new['A25_minus_B26_rating']
    report['match_ids_known'] = False
    report['limitations'] = '未知相手・seed・対応・集約仕様。明細の内容一致0でも固有IDによる重複排除ではない。'
    (HERE / 'comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
    compare()
