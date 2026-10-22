"""公開原票の前回との差を記述。未知の対戦IDを推定して合算しない。"""
import csv,hashlib,json,math,statistics
from collections import Counter
from decimal import Decimal,getcontext
from pathlib import Path

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'2026-10-21_public-r0-r1-recovery'
getcontext().prec=60


def key(row,wall=True):
    row=json.loads(json.dumps(row))
    if not wall:row['detail'].pop('finishedTime',None)
    return json.dumps(row,sort_keys=True,separators=(',',':'))


def main():
    now=json.loads((HERE/'summary.json').read_text());before=json.loads((OLD/'summary.json').read_text())
    result=dict(status='descriptive_snapshot_comparison_only',previous_summary_sha256=hashlib.sha256((OLD/'summary.json').read_bytes()).hexdigest(),agents={},controlled_performance_samples_added=0,submission_zip_identity_verified=False)
    csv_rows=list(csv.DictReader((HERE/'matches.csv').open()))
    assert len(csv_rows)==20
    for arm in ('R0','R1'):
        current=now['agents'][arm];previous=before['agents'][arm]
        source=next(s for s in now['sources'] if s['agent']==arm);oldsource=next(s for s in before['sources'] if s['agent']==arm)
        raw=HERE/source['saved'];oldraw=OLD/oldsource['saved']
        assert hashlib.sha256(raw.read_bytes()).hexdigest()==source['sha256']
        assert hashlib.sha256(oldraw.read_bytes()).hexdigest()==oldsource['sha256']
        if Path(source['source']).exists():assert Path(source['source']).read_bytes()==raw.read_bytes()
        data=json.loads(raw.read_text());olddata=json.loads(oldraw.read_text())
        rows=data[1:];previous_rows=olddata[1:];counts=Counter(r['result'] for r in rows)
        assert counts==current['detail_record'] and len(rows)==current['detail_count']==10
        values=[r['detail']['scores'][r['own']] for r in rows]
        assert math.isclose(statistics.mean(values),float(current['mean_own_score']),abs_tol=1e-14)
        assert math.isclose(statistics.stdev(values)/math.sqrt(len(values)),float(current['descriptive_se']),abs_tol=1e-14)
        csv_scores=[float(r['own_score']) for r in csv_rows if r['agent']==arm]
        assert csv_scores==values
        assert sum(r['detail']['error'] is True for r in rows)==current['errors']==0
        assert all(sum(s.values())==5 for s in current['sides'].values())
        fingerprints=Counter(key(r) for r in rows);old_fingerprints=Counter(key(r) for r in previous_rows)
        coarse=Counter(key(r,False) for r in rows);old_coarse=Counter(key(r,False) for r in previous_rows)
        result['agents'][arm]=dict(rating_before=previous['public_rating'],rating_now=current['public_rating'],rating_change=str(Decimal(current['public_rating'])-Decimal(previous['public_rating'])),
            header_record_change={k:current['header_record'][k]-previous['header_record'][k] for k in current['header_record']},
            header_total_before=previous['header_record_total'],header_total_now=current['header_record_total'],detail_record_before=previous['detail_record'],detail_record_now=current['detail_record'],
            mean_before=previous['mean_own_score'],mean_now=current['mean_own_score'],descriptive_mean_change=str(Decimal(current['mean_own_score'])-Decimal(previous['mean_own_score'])),
            exact_detail_content_overlap=sum((fingerprints&old_fingerprints).values()),content_overlap_excluding_wall_time=sum((coarse&old_coarse).values()),
            new_unique_match_count=None,comparison_basis='candidate labels in filenames only; header populations and match identities unavailable; do not infer number of new matches from header delta')
    (HERE/'comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    (HERE/'verification.json').write_text(json.dumps(dict(status='passed',originals=2,total_bytes=sum(s['bytes'] for s in now['sources']),details=20,errors=0,checks=['Downloads/saved original SHA and bytes','previous original SHA unchanged','direct record/side/error recount','Decimal60 and independent float mean/SE','CSV20 scores equal original order','exact and wall-time-excluded content overlap','header/detail populations separate; no new-match inference'],controlled_performance_samples_added=0,local_model_ray_runs=0,kaggle_runs=0,competition_submission=False),ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
