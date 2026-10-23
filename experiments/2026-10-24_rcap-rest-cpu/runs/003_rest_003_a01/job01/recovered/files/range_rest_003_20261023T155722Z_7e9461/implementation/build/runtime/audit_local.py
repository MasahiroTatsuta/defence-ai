"""全回収/API/純stdlibの原票検算。計時診断と元18戦の追加数を区別。"""
import argparse,json,sys
from pathlib import Path
from pool_data import read,save,sha
from recover import verify_api
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def audit(number):
    spec=read(HERE/'campaign.json');job=spec['jobs'][number-1];dest=HERE/f'job{number:02d}'
    r=verify_api(dest/'recovered',job,spec,ROOT/job['notebook'])
    if r!=read(dest/'recovery_report.json'):raise ValueError('API report changed')
    root=Path(r['run_root']);sys.path.insert(0,str(root/'helpers'))
    from check_result import check_result
    for group in job['blocks']:
        for card in group:check_result(root/'run/matches'/card['card_id'],card)
    result=dict(status='passed',job=number,verified_matches=r['verified_matches'],original_eighteen_matches_added=r['original_eighteen_matches_added'],
        observer_neutral=r.get('observer_neutral'),raw_inventory_sha256=r['archive_inventory_sha256'],performance_samples_added=0)
    save(dest/'audit.json',result);return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--job',type=int,choices=[1,2],required=True);a=p.parse_args();print(audit(a.job))
