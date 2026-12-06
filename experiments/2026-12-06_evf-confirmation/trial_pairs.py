"""凍結の前の試し（EVL探索の判定が出る前に、組を2つとも確かめる）。新しい対戦0・POST0。
組（EVL・EVF と L2・LF）ごとに、この実行dirの写し（experiments/_evf_trial_<候補>、Git対象外・終わったら消す）で
build.py → make_plan.py → analyze.py の JUDGE_SHA256 → test_check.py → test_projection.py → test_analyze.py → make_release.py を通す。
写しでは EVL探索の判定（analysis.json）の代わりに仮の判定ファイル（verdict だけ、組を選ぶ値）を置き、pair.py・stage.py の path だけをそれに向ける。
本物の凍結は、EVL探索の判定が出た後にこの実行dirで同じ手順を行う（写しの結果は使わない）。結果は trial_pairs.json。"""
import json,shutil,subprocess,sys
from common import HERE,ROOT,save,sha,stamp
EVL_ANALYSIS='experiments/2026-12-05_ev1-exploration/analysis.json'
TRIALS=(('noninferior','EVL','EVF'),('stop_EVL','L2','LF'))
JUDGE='experiments/2026-12-05_evf-design/judge.py'
SKIP_DIRS={'runs','live','accepted','__pycache__'}
SKIP_FILES={'trial_pairs.json','controller.out','controller_evf.lock','api_rate.json','api_rate.lock','terminal_cache.json'}


def run(trial,*args):
    r=subprocess.run(['python3','-B',*args],cwd=trial,capture_output=True,text=True,timeout=3600)
    if r.returncode!=0:raise RuntimeError(f'{args} failed in {trial.name}:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}')
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''


def main():
    assert not (HERE/'pair.json').exists() and not (HERE/'release.json').exists(),'trial only before the real freeze'
    assert (HERE/'evf_seed_binding.json').exists()
    out=dict(status='running',at=stamp(),trials={})
    for verdict,base,cand in TRIALS:
        trial=ROOT/'experiments'/('_evf_trial_'+cand)
        if trial.exists():shutil.rmtree(trial)
        trial.mkdir()
        for p in HERE.iterdir():
            if p.name in SKIP_DIRS or p.name in SKIP_FILES:continue
            (shutil.copytree if p.is_dir() else shutil.copy2)(p,trial/p.name,**({'ignore':shutil.ignore_patterns('__pycache__')} if p.is_dir() else {}))
        fake='experiments/'+trial.name+'/fake_evl_analysis.json'
        (trial/'fake_evl_analysis.json').write_text(json.dumps(dict(status='analyzed',stage='exploration',verdict=verdict,note='trial only (not the EVL verdict)'))+'\n')
        for name in ('pair.py','stage.py'):
            t=(trial/name).read_text();assert t.count(EVL_ANALYSIS)==1,name;(trial/name).write_text(t.replace(EVL_ANALYSIS,fake))
        steps={}
        try:
            steps['build']=run(trial,'build.py')
            steps['make_plan']=run(trial,'make_plan.py')
            a=(trial/'analyze.py').read_text();assert a.count("JUDGE_SHA256=''")==1
            (trial/'analyze.py').write_text(a.replace("JUDGE_SHA256=''",f"JUDGE_SHA256='{sha(ROOT/JUDGE)}'"))
            steps['test_check']=run(trial,'test_check.py')
            steps['test_projection']=run(trial,'test_projection.py')
            steps['test_analyze']=run(trial,'test_analyze.py')
            steps['make_release']=run(trial,'make_release.py')
            pair=json.loads((trial/'pair.json').read_text());assert (pair['base'],pair['cand'])==(base,cand)
            ct=json.loads((trial/'check_test.json').read_text())
            out['trials'][cand]=dict(status='passed',evl_verdict=verdict,pair=dict(base=base,cand=cand),steps=steps,
                check_test=dict(base=ct['base'],cand=ct['cand'],rejections={k:bool(v) for k,v in ct['rejections'].items()}),
                local_checks=json.loads((trial/'local_checks.json').read_text())['checks'],
                release_files=len(json.loads((trial/'release.json').read_text())['files_sha256']))
        except Exception as e:
            out['trials'][cand]=dict(status='failed',evl_verdict=verdict,steps=steps,error=str(e)[-4000:])
            save(HERE/'trial_pairs.json',out);raise
        finally:
            shutil.rmtree(trial)
    out['status']='passed';out['note']='trial copies removed; nothing from the trials is used by the real freeze'
    save(HERE/'trial_pairs.json',out)
    print(json.dumps({k:dict(status=v['status'],release_files=v.get('release_files'),rejections=len(v['check_test']['rejections'])) for k,v in out['trials'].items()}))

if __name__=='__main__':main()
