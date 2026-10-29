"""承認済み13hの全工程予算とseed監査、新Source昇格。旧原本は不変。"""
import ast,csv,gzip,hashlib,json,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import build_bundle,verify_bundle
SEEDS=dict(smoke=26970000,main=26972000,smoke_replay=26976001,main_replay=26976002)
SMOKE=4500;MAIN=24400;INSPECT=1800

def seed_audit():
    proposed=set(range(SEEDS['smoke'],SEEDS['smoke']+4))|set(range(SEEDS['main'],SEEDS['main']+2048))|{SEEDS['smoke_replay'],SEEDS['main_replay']}
    known=set();ranges=set();pins={};bundles={}
    def visit(x):
        if type(x) is int:
            if x>=1000000:known.add(x)
        elif isinstance(x,dict):
            if type(x.get('seed')) is int and type(x.get('max_issued')) is int and x['max_issued']>0:ranges.add((x['seed'],x['seed']+x['max_issued']-1))
            if type(x.get('scenario_seed_first')) is int and type(x.get('scenario_seed_last')) is int:ranges.add((x['scenario_seed_first'],x['scenario_seed_last']))
            for name in ('training_ranges','known_training_ranges'):
                for pair in x.get(name,[]):
                    if isinstance(pair,list) and len(pair)==2 and all(type(v) is int for v in pair):ranges.add(tuple(pair))
            for v in x.values():visit(v)
        elif isinstance(x,list):
            for v in x:visit(v)
    cmd=['rg','--files','experiments']
    for name in ('config.json','cards.json','cards.csv','metrics.json','*spec*.json','*plan*.json','*seed*.json','campaign.json','preparation.json','job.json'):cmd+=['-g',name]
    for n in sorted(subprocess.check_output(cmd,cwd=ROOT,text=True).splitlines()):
        p=ROOT/n
        if HERE in p.parents:continue
        pins[n]=sha(p)
        if p.suffix=='.csv':
            for row in csv.DictReader(p.open()):
                if row.get('seed'):known.add(int(row['seed']))
        else:visit(read(p))
    for p in sorted((ROOT/'experiments').glob('*/bundles/*.zip')):
        if HERE in p.parents:continue
        bundles[str(p.relative_to(ROOT))]=sha(p)
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.endswith('.json'):visit(json.loads(z.read(n)))
    collision=sorted(s for s in proposed if s in known or any(a<=s<=b for a,b in ranges))
    if collision:raise ValueError('new seed collision: '+str(collision[:10]))
    proof=dict(status='no_known_collision',at=stamp(),seed_values=SEEDS,training_ranges=[[SEEDS['smoke'],SEEDS['smoke']+3],[SEEDS['main'],SEEDS['main']+2047]],collision=[],scanned_files_sha256=pins,source_archives_sha256=bundles,known_ranges=sorted(ranges),known_integer_values=len(known),unknown_random_history_not_guaranteed=True,cpp_rng_state_captured=False)
    with gzip.GzipFile(str(HERE/'seed_audit.json.gz'),'wb',mtime=0) as f:f.write(json.dumps(proof,ensure_ascii=False,separators=(',',':')).encode())
    save(HERE/'seed_binding.json',dict(status='audited_reserved',seed_values=SEEDS,audit_sha256=sha(HERE/'seed_audit.json.gz'),scenario_ranges=proof['training_ranges']))

def prepare():
    if (HERE/'source_reference.json').exists():raise FileExistsError('source immutable')
    seed_audit();approval=read(HERE/'approval.json');assert approval['approved'] and approval['cap_seconds']==46800
    old=ROOT/'experiments/2026-10-29_o1-raw-source-ready';ref=read(old/'source_reference.json');verify_bundle(old/'bundles/o1_raw_learning_sources.zip',ref)
    with tempfile.TemporaryDirectory(prefix='raw-promote-') as tmp:
        stage=Path(tmp)
        with zipfile.ZipFile(old/'bundles/o1_raw_learning_sources.zip') as z:
            for n in ref['files']:
                p=stage/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
        for mode in ('smoke','main'):
            for arm in ('Ctrain','O1_raw'):
                p=stage/mode/arm/'config.json';c=read(p);c['pool']['seed']=SEEDS[mode];c['match_maker_args']['seed']=SEEDS[mode];c['match_maker_args']['pool']['seed']=SEEDS[mode];c['train_args']['Learner']['seed']=SEEDS[mode];c['train_args']['Learner']['r1_replay_seed']=SEEDS[mode+'_replay'];save(p,c)
        save(stage/'gpu_cap_approval.json',approval);save(stage/'seed_binding.json',read(HERE/'seed_binding.json'))
        save(stage/'launch_policy.json',dict(native_allowed=True,study_cap_seconds=46800,approval_sha256=sha(stage/'gpu_cap_approval.json'),seed_binding_sha256=sha(stage/'seed_binding.json')))
        (stage/'raw_launch_policy.py').write_text('''"""承認・新seedと、POST直前の全工程GPU予約をnative前に確認。"""
import hashlib,json,os
from pathlib import Path
def require_prepared_only(runtime):
    runtime=Path(runtime);read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    p=read(runtime/'launch_policy.json');a=read(runtime/'gpu_cap_approval.json');s=read(runtime/'seed_binding.json')
    if p.get('native_allowed') is not True or a.get('approved') is not True or a['cap_seconds']!=46800 or p['approval_sha256']!=sha(runtime/'gpu_cap_approval.json') or p['seed_binding_sha256']!=sha(runtime/'seed_binding.json') or s['status']!='audited_reserved':raise ValueError('raw native approval/seed binding missing')
    report=read(Path(os.environ['POOL_OUTPUT_DIR'])/'host_gpu_reservation.json')
    if report.get('permitted') is not True or report.get('study_cap_seconds')!=46800 or report.get('active_gpu_booking_keys'):raise ValueError('GPU全工程予約が未確認')
    for mode in ('smoke','main'):
        for arm in ('Ctrain','O1_raw'):
            c=read(runtime/mode/arm/'config.json')
            if type(c['pool']['seed']) is not int or c['pool']['seed']!=s['seed_values'][mode]:raise ValueError('seed config binding differs')
''')
        p=stage/'run_native.py';s=p.read_text();assert s.count('timeout=300)')==1 and s.count('timeout=2220 if mode == "smoke" else 11220')==1
        s=s.replace('timeout=300)','timeout=120)').replace('timeout=2220 if mode == "smoke" else 11220','timeout=600 if mode == "smoke" else 11220');p.write_text(s)
        c=read(stage/'raw_contract.json');c.update(budget13h_approved=True,new_seeds_bound=True,launch_ready=False);save(stage/'raw_contract.json',c)
        files={str(p.relative_to(stage)):p for p in stage.rglob('*') if p.is_file()}
        for p in files.values():
            if p.suffix=='.py':ast.parse(p.read_bytes(),feature_version=(3,10))
        result=build_bundle(files,HERE/'bundles/o1_raw_learning_sources.zip')
    save(HERE/'source_reference.json',result)
    budget=read(ROOT/'experiments/2026-10-29_o1-restart-review/budget_proposal.json');base=next(x for x in budget['options'] if x['proposed_all_attempts_cap_hours']==13)
    total=13338.334+SMOKE+MAIN+INSPECT
    save(HERE/'full_pipeline_budget.json',dict(status='approved13h_pending_live_preflight',approval_sha256=sha(HERE/'approval.json'),all_gpu_attempts_cap_seconds=46800,historical_spent_seconds=13338.334,smoke_lease_seconds=SMOKE,main_future_seconds=MAIN,inspection_retry_future_seconds=INSPECT,total_upper_seconds=total,margin_seconds=46800-total,retention_cap_bytes=10*1024**3,total_retention_reserved_bytes=base['provisional_retention_bytes'],all_prior_data_and_transfer_retained=True,local_free_minimum_bytes=12*1024**3,source_output_cap_bytes=32*1024**2,smoke_output_cap_bytes=256*1024**2,stage_parts_seconds=dict(input=100,setup=900,environment=300,numeric_selftest_both=240,training_both=1200,fixed_batch_both=1200,final_cpu=300,exit=60,margin=200)))
    print('新seed監査・13h予約・昇格Source準備完了',len(result['files']))
if __name__=='__main__':prepare()
