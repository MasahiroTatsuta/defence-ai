"""7戦の固定カード実行。各対戦はfresh native process、共通資産は不変。"""
from pathlib import Path
import time
from pool_data import read,save,sha
from runtime import run

def execute(out,repo,spec,job,python,helpers,env,deadline):
    from check_output import verify_match
    out,repo,helpers=Path(out),Path(repo),Path(helpers)
    for card in job['schedule']:
        dest=out/'matches'/card['card_id'];dest.mkdir(parents=True)
        save(dest/'card.json',card)
        run([python,str(helpers/'zip_worker.py'),str(dest),str(dest/'card.json')],dest/'match.log',timeout=1800,deadline=deadline,cwd=repo,env=env)
        # The same Python3.10 also independently checks native results before the next card.
        run([python,str(helpers/'zip_verify_match.py'),str(dest),str(out/'campaign.json'),str(out/'job.json')],dest/'check.log',timeout=120,deadline=deadline,cwd=repo,env=env)
        if sum(p.stat().st_size for p in out.rglob('*') if p.is_file())>job['output_lease_bytes']:raise RuntimeError('output lease exceeded')
    save(out/'zip_after_matches.json',dict(zip_sha256=sha(out/'submission'/spec['packages'][job['arm']]['name']),
        packages={name:{p.name:sha(p) for p in (repo/name).iterdir() if p.is_file()}
                  for name in ('FinalAgent','MirrorAgent','FinalL50')}))
