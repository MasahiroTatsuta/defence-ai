"""凍結（初回POSTの前に1回だけ）：この実行dirのコード・設定・seed・凍結物のSHAを release.json に固定する。launch.post は全ファイルのSHAを照合してからPOSTする。
前提：seed_audit.py・build.py・make_plan.py を実行し、analyze.py の JUDGE_SHA256 を固定し、test_check.py（check_test.json）・test_projection.py（local_checks.json）・
test_analyze.py に合格していること。"""
import json,subprocess
from common import HERE,ROOT,read,save,sha
EXCLUDE_DIRS={'runs','live','accepted','__pycache__'}
EXCLUDE_FILES={'release.json','controller.log','controller.lock','controller_evf.lock','controller_evfc.lock','controller.out','stall_watch.log','api_rate.json','api_rate.lock','terminal_cache.json','seed_audit.log'}


def main():
    dest=HERE/'release.json';assert not dest.exists(),'release.json is written once before the first POST'
    plan=read(HERE/'plan.json');fixed=read(HERE/'source_manifest.json')
    lc=read(HERE/'local_checks.json')
    pair=read(HERE/'pair.json')
    assert lc['status']=='passed' and lc['source_manifest_SHA256']==sha(HERE/'source_manifest.json') and lc['check_test_SHA256']==sha(HERE/'check_test.json') and lc['plan_SHA256']==sha(HERE/'plan.json')
    assert lc['pair_SHA256']==sha(HERE/'pair.json')==fixed['EVF']['pair_SHA256'] and lc['pair']==plan['pair']==fixed['EVF']['pair']==dict(base=pair['base'],cand=pair['cand'])
    assert plan['evf_seed_binding_SHA256']==sha(HERE/'evf_seed_binding.json')==fixed['seed_binding_SHA256']
    from stage import PHASE,PREVIOUS
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path']) and plan['previous_gate']['path']==PREVIOUS['path'] and plan['previous_gate']['value'] in PREVIOUS['allowed']
    assert pair['evl_analysis']['SHA256']==sha(ROOT/pair['evl_analysis']['path'])
    if PHASE=='exploration':assert plan['previous_gate']['value']==pair['evl_verdict'] and plan['previous_gate']['path']==pair['evl_analysis']['path']
    import analyze
    judge=ROOT/'experiments/2026-12-05_evf-design/judge.py';assert analyze.JUDGE_SHA256==sha(judge)==fixed['judge']['SHA256']
    design=ROOT/'experiments/2026-12-05_evf-design/design.md';assert sha(design)==fixed['design']['SHA256']
    subprocess.run(['python3','-B','test_judge.py'],cwd=judge.parent,check=True,capture_output=True)
    subprocess.run(['python3','-B','test_analyze.py'],cwd=HERE,check=True,capture_output=True)
    files={}
    for p in sorted(HERE.rglob('*')):
        rel=p.relative_to(HERE)
        if not p.is_file() or rel.parts[0] in EXCLUDE_DIRS or '__pycache__' in rel.parts or p.name in EXCLUDE_FILES or p.suffix in ('.log','.saving'):continue
        files[str(rel)]=sha(p)
    for need in ('plan.json','pair.json','pair.py','source_manifest.json','evf_source.zip','evf_helpers.zip','evf_opponents.json','evf_seed_binding.json','analyze.py','verify.py','build.py','make_plan.py','stage.py','clock.json',
                 'launch.py','control.py','helpers/s1_check.py','helpers/s1_probe.py','helpers/evf_verify.py','helpers/evf_reference.py','helpers/ev1_verify.py','helpers/ev1_reference.py','helpers/l2_verify.py',
                 'check_test.json','local_checks.json'):
        assert need in files,need
    src=ROOT/'experiments/2026-12-05_evf-source'
    save(dest,dict(status='frozen_before_first_POST',files_sha256=files,judge=dict(path=str(judge.relative_to(ROOT)),sha256=sha(judge)),
         design=dict(path=str(design.relative_to(ROOT)),sha256=sha(design)),
         pair=dict(base=pair['base'],cand=pair['cand'],evl_verdict=pair['evl_verdict']),
         derived_from='experiments/2026-12-05_ev1-exploration (Notebook, arm/hunter/BMR assembly, per-match opponent binding, controller/recover/verify) with the arms given by pair.json '
                      '(EVL/EVF or L2/LF from evf-source), the EVF control trace (evf_control.jsonl.xz) checked by evf_verify, and the launcher of experiments/2026-12-05_e2-exploration '
                      '(own slug prefix, slot yielding, git retry) plus a bounded retry of the pre-POST owner listing',
         previous_gate=dict(path=plan['previous_gate']['path'],SHA256=plan['previous_gate']['SHA256'],value=plan['previous_gate']['value']),
         candidate_source=dict(local_checks_SHA256=sha(src/'local_checks.json'),l2_base_checks_SHA256=sha(src/'l2_base_checks.json'),verify_checks_SHA256=sha(src/'verify_checks.json'),
                               candidate_manifest_SHA256=sha(src/'candidate_manifest.json'))))
    print('release.json written:',len(files),'files')

if __name__=='__main__':main()
