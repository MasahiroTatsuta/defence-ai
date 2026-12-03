"""凍結（初回POSTの前に1回だけ）：この実行dirのコード・設定・seed・凍結物のSHAを release.json に固定する。launch.post は全ファイルのSHAを照合してからPOSTする。
前提：decide_config.py・build.py・make_plan.py を実行し、analyze.py の JUDGE_SHA256 を固定し、test_projection.py（local_checks.json）と test_analyze.py に合格していること。"""
import json,subprocess
from common import HERE,ROOT,read,save,sha
EXCLUDE_DIRS={'runs','live','accepted','__pycache__'}
EXCLUDE_FILES={'release.json','controller.log','controller.lock','stall_watch.log','api_rate.json','api_rate.lock','terminal_cache.json','seed_audit.log'}


def main():
    dest=HERE/'release.json';assert not dest.exists(),'release.json is written once before the first POST'
    cfg=read(HERE/'g2_config.json');plan=read(HERE/'plan.json');fixed=read(HERE/'source_manifest.json')
    assert read(HERE/'local_checks.json')['status']=='passed' and read(HERE/'local_checks.json')['source_manifest_SHA256']==sha(HERE/'source_manifest.json')
    assert plan['config']==cfg==fixed['config'] and plan['g2_config_SHA256']==sha(HERE/'g2_config.json')
    import analyze
    judge=ROOT/'experiments/2026-12-03_g2-design/judge.py';assert analyze.JUDGE_SHA256==sha(judge)==fixed['judge']['SHA256']
    subprocess.run(['python3','-B','test_analyze.py'],cwd=HERE,check=True,capture_output=True)
    files={}
    for p in sorted(HERE.rglob('*')):
        rel=p.relative_to(HERE)
        if not p.is_file() or rel.parts[0] in EXCLUDE_DIRS or '__pycache__' in rel.parts or p.name in EXCLUDE_FILES or p.suffix in ('.log','.saving'):continue
        files[str(rel)]=sha(p)
    for need in ('plan.json','source_manifest.json','g2_source.zip','g2_helpers.zip','g2_config.json','g2_seed_binding.json','analyze.py','verify.py','build.py','helpers/g2_verify.py','helpers/s1_check.py','helpers/s1_probe.py'):
        assert need in files,need
    v2=ROOT/'experiments/2026-12-03_v2-screen/analysis.json'
    save(dest,dict(status='frozen_before_first_POST',files_sha256=files,judge=dict(path=str(judge.relative_to(ROOT)),sha256=sha(judge)),
         design=dict(path='experiments/2026-12-03_g2-design/design.md',sha256=sha(ROOT/'experiments/2026-12-03_g2-design/design.md')),
         config=cfg,base_decision=dict(path=str(v2.relative_to(ROOT)),SHA256=sha(v2),route=read(v2)['route'],consistent_hunters=read(v2)['consistent_hunters']),
         derived_from='experiments/2026-12-01_s3-exploration (Notebook/controller/recover/verify/helpers, G/H blocks, s1_check) and experiments/2026-12-03_v2-screen (arm and hunter assembly from the R0 13 files, per-match opponent binding, two NN factories); '
                      'base = V2 arm members, candidate = experiments/2026-12-03_g2-source candidate ZIP, hunters = V2 opponent members, B26/A25 = S3 exploration projection',
         previous_gate=dict(path=plan['previous_gate']['path'],SHA256=plan['previous_gate']['SHA256'],value=plan['previous_gate']['value']),
         candidate_source=dict(local_checks_SHA256=sha(ROOT/'experiments/2026-12-03_g2-source/local_checks.json'),verify_checks_SHA256=sha(ROOT/'experiments/2026-12-03_g2-source/verify_checks.json'),
                               candidate_manifest_SHA256=sha(ROOT/'experiments/2026-12-03_g2-source/candidate_manifest.json'))))
    print('release.json written:',len(files),'files')

if __name__=='__main__':main()
