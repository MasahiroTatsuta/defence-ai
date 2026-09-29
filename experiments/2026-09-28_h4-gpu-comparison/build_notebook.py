"""成功済みdefence-ai6保存版4をInputに使う、2条件GPU比較Notebookを生成。"""
import ast
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/'experiments/2026-09-28_h4-gpu-smoke/recovered/gpu_h4_smoke_20260928T081439Z_529746'
HELPER_NAMES=('comparison_matchmaker.py','prepare_pair.py','launch_compare.py','preflight_compare.py','verify_arm.py','verify_pair.py')


def build():
    summary=json.loads((BASE/'summary.json').read_text())
    manifest={k:summary[k] for k in ('source_sha256','wheel_sha256')}
    digest=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    helpers={n:(HERE/n).read_text() for n in HELPER_NAMES}
    old=json.loads((BASE/'defence-ai6.ipynb').read_text())
    old_codes=[''.join(c['source']) for c in old['cells'] if c['cell_type']=='code']
    cell1='''import hashlib, json, os, shutil, subprocess, sys, tempfile, time, uuid
from pathlib import Path
from datetime import datetime, timezone
SMOKE_STARTED=time.monotonic()
SMOKE_DEADLINE=SMOKE_STARTED+8*3600
subprocess.run(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],check=True,timeout=30)
OUT=Path('/kaggle/working')/('gpu_h4_compare_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6])
OUT.mkdir();PAYLOAD=OUT/'payload';PAYLOAD.mkdir()
'''+f'EXPECTED_MANIFEST={manifest!r}\nMANIFEST_SHA256={digest!r}\nHELPERS={helpers!r}\nSOURCE_RUN={BASE.name!r}\n'+'''
seen=set();candidates=[]
for directory,subdirs,names in os.walk('/kaggle/input',followlinks=True):
    stat=os.stat(directory);identity=(stat.st_dev,stat.st_ino)
    if identity in seen:subdirs[:]=[];continue
    seen.add(identity)
    if Path(directory).resolve().name==SOURCE_RUN and 'summary.json' in names:candidates.append(Path(directory))
source=None
for candidate in sorted(candidates):
    data=json.loads((candidate/'summary.json').read_text())
    manifest={k:data[k] for k in ('source_sha256','wheel_sha256')}
    if data['status']=='passed_pending_recovery' and data['checkpoint_check']['status']=='passed' and manifest==EXPECTED_MANIFEST:
        source=candidate;break
if source is None:raise FileNotFoundError('Inputにdefence-ai6保存版4 Outputが必要です')
SOURCE_HASHES=dict(EXPECTED_MANIFEST['source_sha256']);WHEEL_HASHES=EXPECTED_MANIFEST['wheel_sha256']
for name,digest in SOURCE_HASHES.items():
    src=source/'payload'/name;dest=PAYLOAD/name
    assert src.resolve().is_relative_to((source/'payload').resolve()) and dest.resolve().is_relative_to(PAYLOAD.resolve())
    content=src.read_bytes();assert hashlib.sha256(content).hexdigest()==digest,name
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(content)
BASE_SOURCE_HASHES=dict(SOURCE_HASHES)
weight_sha='0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d'
assert hashlib.sha256((source/'Learner-50.pth').read_bytes()).hexdigest()==weight_sha
shutil.copy2(source/'Learner-50.pth',OUT/'Learner-50.pth')
for name,content in HELPERS.items():
    (PAYLOAD/'helpers'/name).write_text(content)
    SOURCE_HASHES['helpers/'+name]=hashlib.sha256(content.encode()).hexdigest()
sys.path.insert(0,str(PAYLOAD/'helpers'))
from runtime import run,save
from find_distribution import select_distribution
REPO=PAYLOAD/'sample'
state=dict(status='preparing',comparison_revision=1,source_run=SOURCE_RUN,base_manifest_sha256=MANIFEST_SHA256,
           base_source_sha256=BASE_SOURCE_HASHES,source_sha256=SOURCE_HASHES,wheel_sha256=WHEEL_HASHES,
           initial_weight_sha256=weight_sha,training_target_seconds_per_arm=10800,notebook_budget_seconds=28800,arms={})
save(OUT/'summary.json',state)
print('GPU比較の保存先:',OUT)
'''
    cell2=old_codes[1].replace('/tmp/gpu_h4_smoke_venv310','/tmp/gpu_h4_compare_venv310')
    cell3='''try:
    run([PY,str(PAYLOAD/'helpers/environment_check.py'),str(OUT)],OUT/'environment_check.log',
        timeout=300,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)
    run([PY,str(PAYLOAD/'helpers/prepare_pair.py'),str(OUT)],OUT/'prepare_pair.log',
        timeout=120,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)
    for color in ('Blue','Red'):
        run([PY,str(PAYLOAD/'helpers/preflight_compare.py'),str(OUT/'B_h4/training_config.yaml'),color],
            OUT/'B_h4'/('preflight_'+color+'.log'),timeout=600,deadline=SMOKE_DEADLINE,cwd=REPO,env=dict(env,CUDA_VISIBLE_DEVICES=''))
        assert json.loads((OUT/'B_h4'/('preflight_'+color+'.json')).read_text())['status']=='passed'
    state['status']='ready_to_train'
except Exception as exc:
    state.update(status='failed',reason=str(exc));raise
finally:
    save(OUT/'summary.json',state)
'''
    cell4='''assert state['status']=='ready_to_train'
try:
    for arm in ('A_control','B_h4'):
        if SMOKE_DEADLINE-time.monotonic()<3*3600+20*60+10*60:
            raise TimeoutError('残り時間が不足しています。'+arm+'を短縮実行せず停止します')
        dest=OUT/arm
        state.update(status='training',active_arm=arm);state['arms'][arm]={'status':'training'}
        save(OUT/'summary.json',state)
        process_seconds=run([PY,'-u',str(PAYLOAD/'helpers/launch_compare.py'),str(dest/'training_config.yaml')],
            dest/'training.log',timeout=3*3600+20*60,deadline=SMOKE_DEADLINE-5*60,cwd=REPO,env=env)
        run([PY,str(PAYLOAD/'helpers/verify_arm.py'),str(dest)],dest/'checkpoint_check.log',
            timeout=240,deadline=SMOKE_DEADLINE,cwd=REPO,env=dict(env,CUDA_VISIBLE_DEVICES=''))
        report=json.loads((dest/'checkpoint_check.json').read_text())
        assert report['status']=='passed' and report['reached_target']
        state['arms'][arm]=dict(status='passed',training_process_seconds=process_seconds,checkpoint_check=report)
        save(OUT/'summary.json',state)
    run([PY,str(PAYLOAD/'helpers/verify_pair.py'),str(OUT)],OUT/'comparison_check.log',
        timeout=120,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)
    report=json.loads((OUT/'comparison_check.json').read_text())
    assert report['status']=='passed_pending_recovery'
    state.update(status='passed_pending_recovery',comparison_check=report)
except Exception as exc:
    state.update(status='failed',reason=str(exc));raise
finally:
    state['elapsed_seconds']=time.monotonic()-SMOKE_STARTED
    state['saved_checkpoints']=sorted(str(p.relative_to(OUT)) for p in OUT.glob('*/training/*/policies/checkpoints/Learner-*.pth'))
    save(OUT/'summary.json',state)
    print('結果:',state['status'],'保存先:',OUT)
'''
    intro=(HERE/'plan.md').read_text();nb=dict(nbformat=4,nbformat_minor=4,metadata=old['metadata'],
        cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]);md=intro
    # 実行環境由来の古いNotebook識別情報を引き継がない。
    nb['metadata']={'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}}
    for i,code in enumerate((cell1,cell2,cell3,cell4),1):
        ast.parse(code);nb['cells'].append(dict(cell_type='code',metadata={},source=code.splitlines(True),execution_count=None,outputs=[]))
        md+=f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    content=json.dumps(nb,ensure_ascii=False,indent=1)+'\n';assert len(content.encode())<1000000
    (ROOT/'kaggle_nb/notebooks/gpu_h4_comparison.ipynb').write_text(content)
    (ROOT/'kaggle_nb/notebooks/gpu_h4_comparison_cells.md').write_text(md)
    (HERE/'manifest.json').write_text(json.dumps(dict(source_run=BASE.name,base_manifest_sha256=digest,
        source_manifest=manifest,helper_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()}),indent=2)+'\n')
    print('Generated',len(content.encode()),'bytes');return nb


if __name__=='__main__':build()
