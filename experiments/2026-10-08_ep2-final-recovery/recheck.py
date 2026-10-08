"""Independent full raw replay audit in isolated stdlib-only processes."""
import argparse
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--suite',choices=('new','inherited'),required=True)
    parser.add_argument('--part',type=int,choices=(0,1),default=0)
    args=parser.parse_args()
    assert sys.version_info[:2]==(3,10)
    campaign=ROOT/'experiments'/('2026-10-07_ep2-checker-resumption' if args.suite=='new' else '2026-10-07_ep2-execution')
    sys.path.insert(0,str(campaign))
    from campaign_common import plan,read,save,sha
    from verify_campaign import verify_job
    p=plan()
    jobs=p['jobs'][args.part::2] if args.suite=='new' else [p['jobs'][i-1] for i in (1,2)]
    verified=[]
    for job in jobs:
        result=verify_job(job)
        report=campaign/job['name']/'recovery_report.json'
        assert result==read(report),'raw recheck disagrees with saved report'
        verified.append(dict(slug=job['slug'],job=job['job'],phase=job['phase'],matches=result['completed_matches_verified'],
            report=str(report.relative_to(ROOT)),report_sha256=sha(report),inventory_sha256=result['inventory_sha256']))
        print('全原票再検査合格:',job['slug'],result['completed_matches_verified'],'試合',flush=True)
    save(HERE/f'raw_recheck_{args.suite}_{args.part}.json',dict(status='passed',campaign_id=p['campaign_id'],jobs=verified,
        matches=sum(r['matches'] for r in verified),source_sha256=sha(Path(__file__)),no_local_simulator_or_ml=True))


if __name__=='__main__':main()
