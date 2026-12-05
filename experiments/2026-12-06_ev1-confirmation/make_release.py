"""凍結（初回POSTの前に1回だけ）：この実行dirのコード・設定・seed・凍結物のSHAを release.json に固定する。launch.post は全ファイルのSHAを照合してからPOSTする。
前提：seed_audit.py・build.py・make_plan.py を実行し、analyze.py の JUDGE_SHA256 を固定し、test_check.py（check_test.json）・test_projection.py（local_checks.json）・
test_analyze.py に合格していること。"""
import json,subprocess
from common import HERE,ROOT,read,save,sha
EXCLUDE_DIRS={'runs','live','accepted','__pycache__'}
EXCLUDE_FILES={'release.json','controller.log','controller.lock','stall_watch.log','api_rate.json','api_rate.lock','terminal_cache.json','seed_audit.log'}


def main():
    dest=HERE/'release.json';assert not dest.exists(),'release.json is written once before the first POST'
    plan=read(HERE/'plan.json');fixed=read(HERE/'source_manifest.json')
    lc=read(HERE/'local_checks.json')
    assert lc['status']=='passed' and lc['source_manifest_SHA256']==sha(HERE/'source_manifest.json') and lc['check_test_SHA256']==sha(HERE/'check_test.json') and lc['plan_SHA256']==sha(HERE/'plan.json')
    assert plan['ev1_seed_binding_SHA256']==sha(HERE/'ev1_seed_binding.json')==fixed['seed_binding_SHA256']
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path']) and plan['previous_gate']['value'] in __import__('stage').PREVIOUS['allowed']
    import analyze
    judge=ROOT/'experiments/2026-12-05_ev1-design/judge.py';assert analyze.JUDGE_SHA256==sha(judge)==fixed['judge']['SHA256']
    design=ROOT/'experiments/2026-12-05_ev1-design/design.md';assert sha(design)==fixed['design']['SHA256']
    subprocess.run(['python3','-B','test_judge.py'],cwd=judge.parent,check=True,capture_output=True)
    subprocess.run(['python3','-B','test_analyze.py'],cwd=HERE,check=True,capture_output=True)
    files={}
    for p in sorted(HERE.rglob('*')):
        rel=p.relative_to(HERE)
        if not p.is_file() or rel.parts[0] in EXCLUDE_DIRS or '__pycache__' in rel.parts or p.name in EXCLUDE_FILES or p.suffix in ('.log','.saving'):continue
        files[str(rel)]=sha(p)
    for need in ('plan.json','source_manifest.json','ev1_source.zip','ev1_helpers.zip','ev1_opponents.json','ev1_seed_binding.json','analyze.py','verify.py','build.py','make_plan.py','stage.py','clock.json',
                 'helpers/s1_check.py','helpers/s1_probe.py','helpers/ev1_verify.py','helpers/ev1_reference.py','helpers/l2_verify.py','check_test.json','local_checks.json'):
        assert need in files,need
    src=ROOT/'experiments/2026-12-05_ev1-source'
    save(dest,dict(status='frozen_before_first_POST',files_sha256=files,judge=dict(path=str(judge.relative_to(ROOT)),sha256=sha(judge)),
         design=dict(path=str(design.relative_to(ROOT)),sha256=sha(design)),
         derived_from='experiments/2026-12-05_t1-exploration (prepared, not launched: Notebook, arm/hunter/BMR assembly, per-match opponent binding, controller/recover/verify) '
                      'with the arms replaced by L2 (submission ZIP) and EVL (ev1-source candidate ZIP), and the rule check routed to l2_verify / ev1_verify',
         previous_gate=dict(path=plan['previous_gate']['path'],SHA256=plan['previous_gate']['SHA256'],value=plan['previous_gate']['value']),
         candidate_source=dict(local_checks_SHA256=sha(src/'local_checks.json'),l2_base_checks_SHA256=sha(src/'l2_base_checks.json'),verify_checks_SHA256=sha(src/'verify_checks.json'),
                               candidate_manifest_SHA256=sha(src/'candidate_manifest.json'))))
    print('release.json written:',len(files),'files')

if __name__=='__main__':main()
