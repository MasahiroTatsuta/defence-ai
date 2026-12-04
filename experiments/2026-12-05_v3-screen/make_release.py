"""凍結（初回POSTの前に1回だけ）：この実行dirのコード・設定・seed・凍結物のSHAを release.json に固定する。launch.post は全ファイルのSHAを照合してからPOSTする。
前提：seed_audit.py・build.py を実行し、test_check.py（check_test.json）・test_projection.py（local_checks.json）に合格し、make_plan.py で plan.json を書いたこと。"""
import json,subprocess
from common import HERE,ROOT,read,save,sha
EXCLUDE_DIRS={'runs','live','accepted','__pycache__'}
EXCLUDE_FILES={'release.json','controller.log','controller.lock','stall_watch.log','api_rate.json','api_rate.lock','terminal_cache.json','seed_audit.log'}


def main():
    dest=HERE/'release.json';assert not dest.exists(),'release.json is written once before the first POST'
    plan=read(HERE/'plan.json');fixed=read(HERE/'source_manifest.json')
    lc=read(HERE/'local_checks.json');assert lc['status']=='passed' and lc['source_manifest_SHA256']==sha(HERE/'source_manifest.json') and lc['check_test_SHA256']==sha(HERE/'check_test.json')
    assert plan['previous_gate']['SHA256']==sha(HERE/'local_checks.json') and plan['v3_seed_binding_SHA256']==sha(HERE/'v3_seed_binding.json')==fixed['seed_binding_SHA256']
    import analyze
    judge=ROOT/'experiments/2026-12-05_v3-design/judge.py';assert analyze.JUDGE_SHA256==sha(judge)==fixed['judge']['SHA256']
    design=ROOT/'experiments/2026-12-05_v3-design/design.md';assert sha(design)==fixed['design']['SHA256']
    subprocess.run(['python3','-B','test_judge.py'],cwd=judge.parent,check=True,capture_output=True)
    files={}
    for p in sorted(HERE.rglob('*')):
        rel=p.relative_to(HERE)
        if not p.is_file() or rel.parts[0] in EXCLUDE_DIRS or '__pycache__' in rel.parts or p.name in EXCLUDE_FILES or p.suffix in ('.log','.saving'):continue
        files[str(rel)]=sha(p)
    for need in ('plan.json','source_manifest.json','v3_source.zip','v3_helpers.zip','v3_opponents.json','v3_seed_binding.json','analyze.py','verify.py','build.py','make_plan.py',
                 'helpers/s1_check.py','helpers/s1_probe.py','helpers/t1_verify.py','helpers/g2_verify.py','helpers/l2_verify.py','check_test.json','local_checks.json'):
        assert need in files,need
    t1s=ROOT/'experiments/2026-12-05_t1-source';g2s=ROOT/'experiments/2026-12-03_g2-source'
    save(dest,dict(status='frozen_before_first_POST',files_sha256=files,judge=dict(path=str(judge.relative_to(ROOT)),sha256=sha(judge)),
         design=dict(path=str(design.relative_to(ROOT)),sha256=sha(design)),
         derived_from='experiments/2026-12-03_v1-screen (Notebook, arm assembly from the R0 13 files, BenchMark-based opponent, controller/recover/verify) and '
                      'experiments/2026-12-04_g2-exploration (Notebook-side s1_check and the rule verifiers); arms = L2/G2H submission ZIPs and T1/L1H candidate ZIPs',
         previous_gate=dict(path=plan['previous_gate']['path'],SHA256=plan['previous_gate']['SHA256'],value=plan['previous_gate']['value']),
         candidate_sources=dict(T1=dict(local_checks_SHA256=sha(t1s/'local_checks.json'),verify_checks_SHA256=sha(t1s/'verify_checks.json'),candidate_manifest_SHA256=sha(t1s/'candidate_manifest.json')),
                                L1H=dict(local_checks_SHA256=sha(g2s/'local_checks.json'),verify_checks_SHA256=sha(g2s/'verify_checks.json'),candidate_manifest_SHA256=sha(g2s/'candidate_manifest.json')))))
    print('release.json written:',len(files),'files')

if __name__=='__main__':main()
