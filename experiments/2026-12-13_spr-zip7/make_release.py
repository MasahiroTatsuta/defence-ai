"""凍結（初回POSTの前に1回だけ）：この実行dirのコード・設定・seed・凍結物のSHAを release.json に固定する。launch.post は全ファイルのSHAを照合してからPOSTする。
前提：package_actual.py・build.py・make_plan.py を実行し、test_projection.py（local_checks.json）・test_analyze.py・test_slot_gate.py・test_launch_retry.py に合格していること。"""
import json,subprocess
from common import HERE,ROOT,read,save,sha
EXCLUDE_DIRS={'runs','live','accepted','__pycache__'}
EXCLUDE_FILES={'release.json','controller.log','controller.lock','controller_lc.lock','controller.out','stall_watch.log','api_rate.json','api_rate.lock','terminal_cache.json','seed_audit.log'}

def main():
    dest=HERE/'release.json';assert not dest.exists(),'release.json is written once before the first POST'
    plan=read(HERE/'plan.json');fixed=read(HERE/'source_manifest.json');actual=read(HERE/'actual_zip.json')
    lc=read(HERE/'local_checks.json')
    assert lc['status']=='passed' and lc['source_manifest_SHA256']==sha(HERE/'source_manifest.json') and lc['plan_SHA256']==sha(HERE/'plan.json') and lc['actual_zip_SHA256']==actual['zip_sha256']==sha(HERE/actual['name']) and lc['build_SHA256']==sha(HERE/'build.py')
    assert plan['spr_seed_binding_SHA256']==sha(HERE/'spr_seed_binding.json')==fixed['seed_binding_SHA256'] and plan['actual_zip_SHA256']==actual['zip_sha256']
    from stage import PREVIOUS
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path']) and plan['previous_gate']['path']==PREVIOUS['path'] and plan['previous_gate']['value'] in PREVIOUS['allowed']
    assert sha(HERE/'spr_source.zip')==sha(ROOT/'experiments/2026-12-13_spr-screen/spr_source.zip')
    sg=read(HERE/'slot_gate_checks.json')
    assert sg['status']=='passed' and sg['posts']==0 and sg['slot_gate_sha256']==sha(HERE/'slot_gate.py') and sg['launch_sha256']==sha(HERE/'launch.py') and sg['platform_api_sha256']==sha(HERE/'platform_api.py') and sg['test_sha256']==sha(HERE/'test_slot_gate.py')
    lr=read(HERE/'launch_retry_checks.json')
    assert lr['status']=='passed' and lr['launch_sha256']==sha(HERE/'launch.py') and lr['test_sha256']==sha(HERE/'test_launch_retry.py') and lr['posts']==0
    subprocess.run(['python3','-B','test_analyze.py'],cwd=HERE,check=True,capture_output=True)
    files={}
    for p in sorted(HERE.rglob('*')):
        rel=p.relative_to(HERE)
        if not p.is_file() or rel.parts[0] in EXCLUDE_DIRS or '__pycache__' in rel.parts or p.name in EXCLUDE_FILES or p.suffix in ('.log','.saving'):continue
        files[str(rel)]=sha(p)
    for need in ('plan.json','source_manifest.json','spr_source.zip','spr_helpers.zip','spr_opponents.json','spr_seed_binding.json','actual_zip.json',actual['name'],'analyze.py','verify.py','build.py','make_plan.py',
                 'package_actual.py','stage.py','clock.json','design.md','helpers/s1_check.py','helpers/s1_probe.py','helpers/lc_verify.py','helpers/lch_verify.py','helpers/lcd_verify.py','helpers/spr_verify.py','helpers/spr_reference.py','helpers/hr_reference.py','helpers/s3_reference.py','helpers/hg_verify.py','helpers/hg_reference.py','helpers/e2_verify.py','helpers/rc_verify.py','helpers/l2_verify.py','helpers/c0_reference.py','local_checks.json','launch.py','control.py','slot_gate.py'):
        assert need in files,need
    save(dest,dict(status='frozen_before_first_POST',files_sha256=files,
         derived_from='experiments/2026-12-13_lcd-zip7 (prepared from the LCD confirmation code) with the candidate replaced by SPR (rule checks incl. spr_verify -> lcd_verify, as in experiments/2026-12-13_spr-screen) and the projection, opponents and analysis '
                      'of experiments/2026-12-10_lc-zip7 (actual ZIP rebuilt on Kaggle with the same recipe and only its extraction used; H4, BenchMark, C0, self), slug prefix defence-ai-spz, lock controller_lc.lock; gate = the SPR screen first job accepted (user policy: verdict not awaited)',
         previous_gate=plan['previous_gate'],actual_zip=dict(name=actual['name'],sha256=actual['zip_sha256'],bytes=actual['bytes'])))
    print('release.json written:',len(files),'files')

if __name__=='__main__':main()
