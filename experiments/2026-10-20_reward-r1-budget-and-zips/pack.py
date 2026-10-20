"""CPU疎通で固定済みのR0/R1の13ファイルを再現。stdlibのみ。"""
import ast
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREP=ROOT/'experiments/2026-10-20_reward-r1-cpu-prepare'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda data:hashlib.sha256(data).hexdigest()


def members(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or len(names)!=13 or any(n!=Path(n).name for n in names):
            raise ValueError('13 unique flat files required')
        if z.testzip() is not None:raise ValueError('CRC failure')
        return {n:z.read(n) for n in names}


def main():
    binding=read(PREP/'binding.json');weights=read(PREP/'weights_manifest.json');build=read(PREP/'build_manifest.json')
    assert sha(PREP/'binding.json')==build['binding_sha256']
    assert digest(json.dumps({k:v for k,v in binding.items() if k!='binding_sha256'},sort_keys=True).encode())==binding['binding_sha256']
    assert sha(ROOT/'experiments/2026-10-20_reward-r1-main-finalcheck/completion.json')==binding['main_completion_sha256']
    completed=read(ROOT/'experiments/2026-10-20_reward-r1-cpu-completion/completion.json')
    assert completed['verified_matches']==24 and completed['errors']==0 and not completed['performance_started']
    original=ROOT/'submissions/learner50_20261014_candidate.zip'
    assert sha(original)=='e5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994'
    base=members(original)
    assert {n:digest(b) for n,b in base.items()}==binding['c0_members']
    report={}
    for arm in ('R0','R1'):
        item=binding['packages'][arm];cert=item['certificate'];manifest=weights[arm];weight=ROOT/manifest['path']
        assert sha(weight)==manifest['sha256']==cert['sha256']==item['members']['model.pth']
        assert manifest['certificate_sha256']==item['certificate_sha256']
        assert cert['selection']=='last_atomic_checkpoint_before_deadline' and cert['bound_before_cpu_scores']
        for field in ('cpu_load','all_finite','full_state_dict_checked','changed_from_initial','normal_shutdown'):assert cert[field] is True
        files=dict(base,**{'model.pth':weight.read_bytes(),'checkpoint.json':item['checkpoint_json'].encode()})
        assert {n:digest(b) for n,b in files.items()}==item['members']
        assert sorted(n for n in files if files[n]!=base[n])==['checkpoint.json','model.pth']
        for name,data in files.items():
            if name.endswith('.py'):ast.parse(data,filename=name,feature_version=(3,10))
            if name.endswith('.json'):assert isinstance(json.loads(data),dict)
        functions={n.name for n in ast.parse(files['__init__.py']).body if isinstance(n,ast.FunctionDef)}
        assert {'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}<=functions
        assert json.loads(files['checkpoint.json'])['sha256']==digest(files['model.pth'])
        name=f"learner{arm.lower()}_e{cert['epoch']}_20261020_experimental.zip"
        path=ROOT/'submissions'/name;desktop=Path.home()/'Desktop'/name
        if path.exists():assert members(path)==files
        else:
            with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_STORED) as z:
                for filename,data in sorted(files.items()):
                    info=zipfile.ZipInfo(filename,date_time=(2026,10,20,0,0,0));info.compress_type=zipfile.ZIP_STORED
                    info.create_system=3;info.external_attr=0o100644<<16;z.writestr(info,data)
        if desktop.exists():assert sha(desktop)==sha(path),'refuse overwrite of different Desktop file'
        else:shutil.copy2(path,desktop)
        assert members(path)==files and sha(path)==sha(desktop) and path.stat().st_size<64_000_000
        # nativeで実測済みの全8戦の投影とZIPの内部SHAを直接照合。
        native_matches=0
        for source in completed['sources']:
            ref=source['kernel_ref'].split('/')[-1]
            folder='2026-10-20_reward-r1-cpu-first' if ref=='defence-ai295' else f"2026-10-20_reward-r1-cpu-rest-j{int(ref.removeprefix('defence-ai'))-294:02d}"
            archive=ROOT/'experiments'/folder/'job01/recovered'
            assert sha(archive/'inventory.json')==source['inventory_sha256']
            for metric in (archive/'files').glob('*/run/matches/*/metrics.json'):
                m=read(metric)
                if m['card']['variant']==arm:
                    assert m['completed'] and m['failure'] is None and m['projection_sha256']['PoolFocal']==item['members']
                    native_matches+=1
        assert native_matches==8
        report[arm]=dict(name=name,path=str(path.relative_to(ROOT)),desktop_path=str(desktop),zip_bytes=path.stat().st_size,
            zip_sha256=sha(path),files_sha256=item['members'],weight_sha256=cert['sha256'],certificate_sha256=item['certificate_sha256'],epoch=cert['epoch'],optimizer_updates=cert['optimizer_updates'],
            source_c0_zip_sha256=sha(original),changed_files=['checkpoint.json','model.pth'],source_binding_sha256=sha(PREP/'binding.json'),
            cpu_projected_package_matches=native_matches,status='static_verified_final_zip_offline_pending',
            submission_zip_offline_verified=False,performance_verified=False,submitted=False,local_model_loads=0)
    (HERE/'packages.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({a:{k:r[k] for k in ('name','zip_bytes','zip_sha256','cpu_projected_package_matches')} for a,r in report.items()},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
