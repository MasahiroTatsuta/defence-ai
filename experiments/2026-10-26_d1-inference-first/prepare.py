"""固定R0の推論選択だけを切り替える。モデル読込みなし。"""
import ast
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile
from common import HERE, ROOT, read, save, sha


def main():
    if (HERE/'state.json').exists():
        raise ValueError('preserve launched source')
    sys.path.insert(0, str(HERE/'implementation'))
    from range_package import template, write_zip, changed_policy, inspect_zip
    source=ROOT/'submissions/learnerr0_e30_20261024_ready.zip'
    old=read(ROOT/'experiments/2026-10-24_rcap-performance-exploration/zip_readiness.json')['package']
    assert sha(source)==old['zip_sha256']
    with zipfile.ZipFile(source) as z:
        members={n:z.read(n) for n in z.namelist()}
    before={n:hashlib.sha256(b).hexdigest() for n,b in members.items()}
    members['__init__.py']=changed_policy(members['__init__.py'])
    after={n:hashlib.sha256(b).hexdigest() for n,b in members.items()}
    assert [n for n in before if before[n]!=after[n]]==['__init__.py']
    candidate=ROOT/'submissions/learnerr0_d1_e30_20261026_experimental.zip'
    if not candidate.exists():
        write_zip(candidate,members,template(source))
    proof=inspect_zip(candidate,after)
    desktop=Path.home()/'Desktop'/candidate.name
    if desktop.exists():
        assert sha(desktop)==sha(candidate)
    else:
        shutil.copy2(candidate,desktop)
    save(HERE/'package.json',dict(**proof,path=str(candidate.relative_to(ROOT)),desktop_path=str(desktop),
         source_zip_sha256=sha(source),source_weight_sha256=before['model.pth'],
         status='experimental_static_only_not_cpu_verified',only_changed_member='__init__.py',
         allowed_change='getUserPolicy/CpuPolicy last positional bool False -> True'))
    runtime=HERE/'implementation/build/runtime'
    for name in ('contract.py','range_package.py','compress_records.py','factory_probe.py'):
        shutil.copyfile(HERE/'implementation'/name,runtime/name)
    prior=ROOT/'experiments/2026-10-23_rcap-first-cpu/implementation'
    priorplan=read(prior/'plan.json')
    cards=[]
    for variant,measurement,job,index in [('F','baseline','comparison_first',1),('D1','baseline','comparison_first',2),('D1','baseline','neutrality',1),('D1','detail','neutrality',2)]:
        pair='d1_26600000_B26_Red'+('' if job=='comparison_first' else '_neutral')
        identity=pair+'_'+(variant if job=='comparison_first' else measurement)
        cards.append(dict(card_id=identity,block_id=pair,pair_id=pair,color='Red',opponent='B26',seed=26600000,
                          variant=variant,measurement=measurement,position=index,job_id=job,phase='diagnostic',stage='d1_initial'))
    if not (HERE/'stage_clock.json').exists():
        now=datetime.now(timezone.utc)
        save(HERE/'stage_clock.json',dict(started_utc=now.isoformat(),deadline_utc=(now+timedelta(hours=4)).isoformat()))
    baseline=read(ROOT/'experiments/2026-10-24_rcap-performance-exploration/zip_readiness.json')
    # 前回完了時の全保持量にはready ZIPの両コピーと付帯記録余白を含む。
    completion=read(ROOT/'experiments/2026-10-24_rcap-performance-exploration/completion.json')
    retained=completion['all_retained_with_current_protocol_and_receipt_allowance_bytes']+2*old['zip_bytes']+1024**2
    forecast=read(ROOT/'experiments/2026-10-23_range-position-design/budget_report.json')['recommended_scenarios']['R']['performance_raw_bytes']
    cfg=json.loads(members['agent_config.json'])
    plan=dict(cards=cards,variants=dict(F=before,D1=after),agent_configs=dict(F=cfg,D1=cfg),
              policy_deterministic=dict(F=False,D1=True),candidate_zip_sha256=sha(candidate),source_zip_sha256=sha(source),
              zip_template=template(source),base_files=priorplan['base_files'],h4_members=priorplan['h4_members'],
              inherited_helpers=priorplan['inherited_helpers'],cpu=4,action_seconds=3.,memory_gib=7.5,offline=True,warmup=False,
              per_match_seconds=1800,per_match_cap_bytes=128*1024**2,uncompressed_match_cap_bytes=priorplan['uncompressed_match_cap_bytes'],
              total_output_cap_bytes=5*1024**3,min_free_bytes=12*1024**3,stage_clock=read(HERE/'stage_clock.json'),
              planned_matches=4,performance_samples_added=0,
              minimum_reservations=dict(baseline=retained,candidate_copies=2*proof['zip_bytes'],future=forecast+128*1024**2,retry=128*1024**2),
              performance_forecast_only_not_released=True,all_opponent_diagnostics_not_yet_budgeted=True)
    save(HERE/'implementation/plan.json',plan)
    save(HERE/'implementation/source_lineage.json',dict(source_implementation=str(prior.relative_to(ROOT)),
         only_agent_change='isDeterministic False -> True',old_originals_modified=False))
    files=[f for f in (HERE/'implementation').rglob('*') if f.is_file() and f.name!='build_manifest.json' and '__pycache__' not in f.parts]
    for f in files:
        if f.suffix=='.py':ast.parse(f.read_text(),feature_version=(3,10))
    save(HERE/'implementation/build_manifest.json',dict(files={str(f.relative_to(HERE/'implementation')):sha(f) for f in files},
         runtime_files=sorted(f.name for f in runtime.iterdir() if f.is_file())))
    print(dict(candidate=candidate.name,sha256=sha(candidate),bytes=proof['zip_bytes'],cards=4,deadline=plan['stage_clock']['deadline_utc']))


if __name__=='__main__':main()
