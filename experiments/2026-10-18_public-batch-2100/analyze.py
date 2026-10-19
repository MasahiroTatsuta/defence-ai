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
NAMES = {'A25': 'learnera25.txt', 'B26': 'learnerb26.txt'}


def main():
    recovered = HERE / 'recovered'
    recovered.mkdir(exist_ok=True)
    summary = dict(batch_label='2026-10-18 21:00（ユーザー指定、原票に日時なし）',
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
                assert detail['endReason'] == 'ELIMINATION'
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


if __name__ == '__main__':
    main()
