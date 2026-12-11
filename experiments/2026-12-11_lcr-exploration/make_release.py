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
    assert plan['lcr_seed_binding_SHA256']==sha(HERE/'lcr_seed_binding.json')==fixed['seed_binding_SHA256']
    from stage import PHASE,PREVIOUS   # 前段の関門：探索＝HG探索の判定（HR の引き金は HG のもの）、追試＝LCR探索の判定
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path']) and plan['previous_gate']['path']==PREVIOUS['path'] and plan['previous_gate']['value'] in PREVIOUS['allowed']
    sg=read(HERE/'slot_gate_checks.json')   # slot_gate の手元検査が凍結する bytes で合格している
    assert sg['status']=='passed' and sg['posts']==0 and sg['slot_gate_sha256']==sha(HERE/'slot_gate.py') and sg['launch_sha256']==sha(HERE/'launch.py') and sg['platform_api_sha256']==sha(HERE/'platform_api.py') and sg['test_sha256']==sha(HERE/'test_slot_gate.py')
    lr=read(HERE/'launch_retry_checks.json')   # 入力の確認のやり直しの手元検査
    assert lr['status']=='passed' and lr['launch_sha256']==sha(HERE/'launch.py') and lr['test_sha256']==sha(HERE/'test_launch_retry.py') and lr['posts']==0
    import analyze
    judge=ROOT/'experiments/2026-12-11_lcr-design/judge.py';assert analyze.JUDGE_SHA256==sha(judge)==fixed['judge']['SHA256']
    design=ROOT/'experiments/2026-12-11_lcr-design/design.md';assert sha(design)==fixed['design']['SHA256']
    subprocess.run(['python3','-B','test_judge.py'],cwd=judge.parent,check=True,capture_output=True)
    subprocess.run(['python3','-B','test_analyze.py'],cwd=HERE,check=True,capture_output=True)
    files={}
    for p in sorted(HERE.rglob('*')):
        rel=p.relative_to(HERE)
        if not p.is_file() or rel.parts[0] in EXCLUDE_DIRS or '__pycache__' in rel.parts or p.name in EXCLUDE_FILES or p.suffix in ('.log','.saving'):continue
        files[str(rel)]=sha(p)
    for need in ('plan.json','source_manifest.json','lcr_source.zip','lcr_helpers.zip','lcr_opponents.json','lcr_seed_binding.json','analyze.py','verify.py','build.py','make_plan.py','stage.py','clock.json',
                 'helpers/s1_check.py','helpers/s1_probe.py','helpers/lc_verify.py','helpers/lch_verify.py','helpers/lcr_verify.py','helpers/hr_reference.py','helpers/s3_reference.py','helpers/hg_verify.py','helpers/hg_reference.py','helpers/e2_verify.py','helpers/evf_verify.py','helpers/evf_reference.py','helpers/pd_verify.py','helpers/pd_reference.py',
                 'helpers/rc_verify.py','helpers/rc_reference.py','helpers/l2_verify.py','check_test.json','local_checks.json','launch.py','control.py','slot_gate.py','slot_gate_checks.json','launch_retry_checks.json'):
        assert need in files,need
    src=ROOT/'experiments/2026-12-11_lcr-source'
    save(dest,dict(status='frozen_before_first_POST',files_sha256=files,judge=dict(path=str(judge.relative_to(ROOT)),sha256=sha(judge)),
         design=dict(path=str(design.relative_to(ROOT)),sha256=sha(design)),
         derived_from='experiments/2026-12-11_lch-exploration (frozen, launched and judged stop_LCH; itself from the LC confirmation) with the candidate replaced by LCR '
                      '(lcr-source candidate ZIP = LCH candidate + HR), the rule check routed to lc_verify / lcr_verify (RC -> PD -> HR -> E2 -> HG -> L2; HR = the new stage of lcr_verify, '
                      'the other stages = the same lch_verify copies) plus evf_verify on the control trace of both arms, a first-job gate on the four factor counters and the HR mechanism (a)-(c), '
                      'and the same launch.py with slug prefix defence-ai-lrx / -lry and lock controller_lc.lock (E2C yields to it)',
         previous_gate=dict(path=plan['previous_gate']['path'],SHA256=plan['previous_gate']['SHA256'],value=plan['previous_gate']['value']),
         candidate_source=dict(local_checks_SHA256=sha(src/'local_checks.json'),verify_checks_SHA256=sha(src/'verify_checks.json'),
                               candidate_manifest_SHA256=sha(src/'candidate_manifest.json'))))
    print('release.json written:',len(files),'files')

if __name__=='__main__':main()
