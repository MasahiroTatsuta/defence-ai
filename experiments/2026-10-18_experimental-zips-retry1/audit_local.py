"""ML importなし。回収全ファイルと全カードを改めて検算する。"""
import argparse
from pathlib import Path
from pool_data import read,save
from recover import verify_api
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]

def audit(number):
    spec=read(HERE/'campaign.json');job=spec['jobs'][number-1];dest=HERE/f'job{number:02d}'
    report=verify_api(dest/'recovered',job,spec,ROOT/job['notebook'])
    assert report==read(dest/'recovery_report.json')
    save(dest/'audit.json',dict(status='passed',job=number,arm=job['arm'],verified_matches=report['verified_matches'],
        raw_inventory_sha256=report['archive_inventory_sha256'],zip_sha256=report['zip_sha256'],
        performance_verified=False,performance_samples_added=0))
    return report['verified_matches']

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--job',type=int,choices=[1,2,3,4],required=True);a=p.parse_args();print(audit(a.job))
