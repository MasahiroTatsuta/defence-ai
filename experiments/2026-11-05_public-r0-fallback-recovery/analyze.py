"""Downloads公開結果を無変更保存し、先頭recordと明細を分離集計する。stdlibのみ。"""
import csv
import hashlib
import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = 'learnerr0_e30_20261102_fallback.txt'


def main():
    source = Path.home() / 'Downloads' / NAME
    saved = HERE / 'recovered' / NAME
    saved.parent.mkdir(exist_ok=True)
    if saved.exists():
        assert saved.read_bytes() == source.read_bytes(), 'refuse original overwrite'
    else:
        shutil.copy2(source, saved)
    raw = saved.read_bytes()
    data = json.loads(raw, parse_float=Decimal)
    header, details = data[0], data[1:]
    assert details
    rows = []
    for i, match in enumerate(details, 1):
        own, detail = match['own'], match['detail']
        assert own in ('Red', 'Blue') and match['result'] in ('Win', 'Lose', 'Draw')
        assert isinstance(detail['error'], bool)
        score = detail['scores'][own]
        assert isinstance(score, (Decimal, int)) and Decimal(score).is_finite()
        assert abs(sum(detail['scores'].values()) - 1) < Decimal('1e-12')
        rows.append(dict(index=i, own=own, result=match['result'], own_score=str(score),
                         own_alives=str(detail['numAlives'][own]),
                         opponent_alives=str(detail['numAlives']['Blue' if own == 'Red' else 'Red']),
                         end_reason=detail['endReason'], step_count=detail['step_count'],
                         finished_time=str(detail['finishedTime']), error=detail['error']))
    with localcontext() as context:
        context.prec = 60
        scores = [Decimal(row['own_score']) for row in rows]
        mean = sum(scores) / len(scores)
        se = (sum((score - mean) ** 2 for score in scores) / (len(scores)-1) / len(scores)).sqrt()
    summary = dict(recovered_utc=datetime.now(timezone.utc).isoformat(),
                   source=dict(path=str(source), saved=str(saved.relative_to(HERE)), bytes=len(raw),
                               sha256=hashlib.sha256(raw).hexdigest(),
                               download_modified=datetime.fromtimestamp(saved.stat().st_mtime).astimezone().isoformat()),
                   public_rating=str(header['score']), header_record=header['record'],
                   header_record_total=sum(header['record'].values()), detail_count=len(rows),
                   detail_record=dict(Counter(row['result'] for row in rows)),
                   sides={side: dict(Counter(row['result'] for row in rows if row['own'] == side))
                          for side in ('Red', 'Blue')},
                   mean_own_score=str(mean), descriptive_se=str(se),
                   detail_errors=sum(row['error'] for row in rows),
                   end_reasons=dict(Counter(row['end_reason'] for row in rows)),
                   loss_own_alives=dict(Counter(row['own_alives'] for row in rows if row['result'] == 'Lose')),
                   identity_basis='Downloads filename only; submission ID/server ZIP SHA/opponent/seed/environment unverified',
                   header_detail_same_population_verified=False,
                   controlled_performance_samples_added=0)
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    with (HERE / 'matches.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
