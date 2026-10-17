"""固定済みA/Bを実験候補ZIP化。stdlibのみ、PTHを解釈しない。"""
import ast
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def save(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n')

def members(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(set(z.namelist()))==13
        assert all(n==Path(n).name for n in z.namelist())
        return {n:z.read(n) for n in z.namelist()}

def write_zip(path,files):
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_STORED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,date_time=(2026,10,17,0,0,0))
            info.compress_type=zipfile.ZIP_STORED;info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,data)

def main():
    binding=read(ROOT/'experiments/2026-10-17_cpu-timing-resume/cpu_binding.json')
    original=ROOT/'submissions/learner50_20261014_candidate.zip'
    assert sha(original)=='e5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994'
    base=members(original)
    assert {n:hashlib.sha256(b).hexdigest() for n,b in base.items()}==binding['c0_members']
    report={}
    for arm,epoch in [('A',25),('B',26)]:
        item=binding['trained'][arm];cert=item['certificate']
        weight=ROOT/f'checkpoints/2026-10-17_gpu-pool-main/{arm}_Learner-{epoch}.pth'
        assert sha(weight)==cert['sha256']==item['checkpoint']['sha256'] and cert['epoch']==epoch
        assert cert['bound_before_cpu_scores'] and cert['selection']=='last_atomic_checkpoint_before_deadline'
        files=dict(base);files['model.pth']=weight.read_bytes()
        files['checkpoint.json']=(json.dumps(item['checkpoint'],sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()
        assert sorted(n for n in files if files[n]!=base[n])==['checkpoint.json','model.pth']
        for name,data in files.items():
            if name.endswith('.py'):ast.parse(data,filename=name)
            if name.endswith('.json'):assert isinstance(json.loads(data),dict)
        assert json.loads(files['checkpoint.json'])['sha256']==hashlib.sha256(files['model.pth']).hexdigest()
        functions={n.name for n in ast.parse(files['__init__.py']).body if isinstance(n,ast.FunctionDef)}
        assert {'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}<=functions
        path=ROOT/f'submissions/learner{arm.lower()}{epoch}_20261017_experimental.zip'
        desktop=Path.home()/'Desktop'/path.name
        expected={n:hashlib.sha256(b).hexdigest() for n,b in files.items()}
        if path.exists():assert members(path)==files and desktop.exists() and sha(path)==sha(desktop)
        else:
            assert not desktop.exists(),'refuse overwrite'
            write_zip(path,files);shutil.copy2(path,desktop)
        assert members(path)==files and sha(path)==sha(desktop) and path.stat().st_size<=64000000
        report[arm]=dict(status='static_verified_offline_pending',name=path.name,path=str(path.relative_to(ROOT)),
            desktop_path=str(desktop),zip_sha256=sha(path),zip_bytes=path.stat().st_size,files_sha256=expected,
            source_c0_zip_sha256=sha(original),changed_files=['checkpoint.json','model.pth'],
            checkpoint=item['checkpoint'],certificate=item['certificate'],certificate_sha256=item['certificate_sha256'],
            performance_verified=False,performance_matches_added=0,submitted=False,submission_zip_offline_verified=False)
    save(HERE/'packages.json',report)
    print(json.dumps({k:{n:r[n] for n in ('name','zip_bytes','zip_sha256')} for k,r in report.items()},indent=2))

if __name__=='__main__':main()
