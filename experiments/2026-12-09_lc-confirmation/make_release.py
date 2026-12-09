"""凍結（初回POSTの前に1回だけ）：この実行dirのコード・設定・seed・凍結物のSHAを release.json に固定する。launch.post は全ファイルのSHAを照合してからPOSTする。
前提：seed_audit.py・build.py・make_plan.py を実行し、analyze.py の JUDGE_SHA256 を固定し、test_check.py（check_test.json）・test_projection.py（local_checks.json）・
test_analyze.py に合格していること。"""
import json,subprocess
from common import HERE,ROOT,read,save,sha
EXCLUDE_DIRS={'runs','live','accepted','__pycache__'}
EXCLUDE_FILES={'release.json','controller.log','controller.lock','controller_lc.lock','controller.out','stall_watch.log','api_rate.json','api_rate.lock','terminal_cache.json','seed_audit.log'}


def main():
    dest=HERE/'release.json';assert not dest.exists(),'release.json is written once before the first POST'
    plan=read(HERE/'plan.json');fixed=read(HERE/'source_manifest.json')
    lc=read(HERE/'local_checks.json')
    assert lc['status']=='passed' and lc['source_manifest_SHA256']==sha(HERE/'source_manifest.json') and lc['check_test_SHA256']==sha(HERE/'check_test.json') and lc['plan_SHA256']==sha(HERE/'plan.json')
    assert plan['lc_seed_binding_SHA256']==sha(HERE/'lc_seed_binding.json')==fixed['seed_binding_SHA256']
    from stage import PHASE,PREVIOUS   # 追試（12/09）：前段の関門は段階ごと（探索＝LCの選び方、追試＝LC探索の判定）
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path']) and plan['previous_gate']['path']==PREVIOUS['path'] and plan['previous_gate']['value'] in PREVIOUS['allowed']
    if PHASE=='exploration':assert plan['previous_gate']['value']==['E2','EVF','PD','RC']
    sg=read(HERE/'slot_gate_checks.json')   # slot_gate の手元検査が凍結する bytes で合格している
    assert sg['status']=='passed' and sg['posts']==0 and sg['slot_gate_sha256']==sha(HERE/'slot_gate.py') and sg['launch_sha256']==sha(HERE/'launch.py') and sg['platform_api_sha256']==sha(HERE/'platform_api.py') and sg['test_sha256']==sha(HERE/'test_slot_gate.py')
    lr=read(HERE/'launch_retry_checks.json')   # 入力の確認のやり直しの手元検査
    assert lr['status']=='passed' and lr['launch_sha256']==sha(HERE/'launch.py') and lr['test_sha256']==sha(HERE/'test_launch_retry.py') and lr['posts']==0
    import analyze
    judge=ROOT/'experiments/2026-12-06_lc-design/judge.py';assert analyze.JUDGE_SHA256==sha(judge)==fixed['judge']['SHA256']
    design=ROOT/'experiments/2026-12-06_lc-design/run.md';assert sha(design)==fixed['design']['SHA256']
    subprocess.run(['python3','-B','test_judge.py'],cwd=judge.parent,check=True,capture_output=True)
    subprocess.run(['python3','-B','test_analyze.py'],cwd=HERE,check=True,capture_output=True)
    files={}
    for p in sorted(HERE.rglob('*')):
        rel=p.relative_to(HERE)
        if not p.is_file() or rel.parts[0] in EXCLUDE_DIRS or '__pycache__' in rel.parts or p.name in EXCLUDE_FILES or p.suffix in ('.log','.saving'):continue
        files[str(rel)]=sha(p)
    for need in ('plan.json','source_manifest.json','lc_source.zip','lc_helpers.zip','lc_opponents.json','lc_seed_binding.json','analyze.py','verify.py','build.py','make_plan.py','stage.py','clock.json',
                 'helpers/s1_check.py','helpers/s1_probe.py','helpers/lc_verify.py','helpers/e2_verify.py','helpers/evf_verify.py','helpers/evf_reference.py','helpers/pd_verify.py','helpers/pd_reference.py',
                 'helpers/rc_verify.py','helpers/rc_reference.py','helpers/l2_verify.py','check_test.json','local_checks.json','launch.py','control.py','slot_gate.py','slot_gate_checks.json','launch_retry_checks.json'):
        assert need in files,need
    src=ROOT/'experiments/2026-12-06_lc-source'
    save(dest,dict(status='frozen_before_first_POST',files_sha256=files,judge=dict(path=str(judge.relative_to(ROOT)),sha256=sha(judge)),
         design=dict(path=str(design.relative_to(ROOT)),sha256=sha(design)),
         derived_from='experiments/2026-12-06_rc-exploration (frozen and launched: Notebook, arm/hunter/BMR assembly, per-match opponent binding, controller/recover/verify) '
                      'with the arms replaced by L2 (submission ZIP) and LC (lc-source candidate ZIP = L2 + E2, EVF, PD, RC), the rule check routed to l2_verify / lc_verify '
                      '(RC -> PD -> E2 -> L2 chain; RC and PD rows read the NN inputs in calls.jsonl.xz) plus evf_verify on the control trace (evf_control.jsonl.xz, as in the EVF exploration), '
                      'a first-job gate on all four factor counters, and launch.py of experiments/2026-12-08_rc-confirmation with slug prefix defence-ai-lcx / -lcy, lock controller_lc.lock, '
                      'no slot yielding (the four confirmations yield to controller_lc.lock), slot_gate, bounded retry of the pre-POST listing and input check)',
         previous_gate=dict(path=plan['previous_gate']['path'],SHA256=plan['previous_gate']['SHA256'],value=plan['previous_gate']['value']),
         candidate_source=dict(local_checks_SHA256=sha(src/'local_checks.json'),verify_checks_SHA256=sha(src/'verify_checks.json'),
                               candidate_manifest_SHA256=sha(src/'candidate_manifest.json'))))
    print('release.json written:',len(files),'files')

if __name__=='__main__':main()
