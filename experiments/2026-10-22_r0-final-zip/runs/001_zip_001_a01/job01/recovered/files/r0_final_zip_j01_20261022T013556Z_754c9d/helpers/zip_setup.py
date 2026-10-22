"""固定GPU Inputからローカル最終ZIPと同一bytesを再現し実展開する。"""
from pathlib import Path
import hashlib,zipfile
from pool_data import save,sha,verify_binding,selected_checkpoint
from artifacts import extract_zip


def install(out,repo,spec,job):
    out,repo=Path(out),Path(repo);package=spec['packages'][job['arm']]
    verify_binding(spec['cpu_binding'])
    path=out/'submission'/package['name']
    binding=spec['cpu_binding'];selected=binding['selected_r0']
    files={p.name:p.read_bytes() for p in (repo/'FinalL50').iterdir() if p.is_file()}
    assert {n:hashlib.sha256(v).hexdigest() for n,v in files.items()}==binding['c0_members']
    item=dict(certificate=selected['certificate'],certificate_sha256=selected['certificate_sha256'],checkpoint=dict(sha256=selected['members']['model.pth']))
    files['model.pth']=selected_checkpoint(item).read_bytes()
    files['checkpoint.json']=selected['checkpoint_json'].encode()
    assert {n:hashlib.sha256(v).hexdigest() for n,v in files.items()}==package['files_sha256']
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_STORED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,date_time=(2026,10,20,0,0,0));info.compress_type=zipfile.ZIP_STORED
            info.create_system=3;info.external_attr=0o100644<<16;z.writestr(info,data)
    assert path.stat().st_size==package['zip_bytes']<=64000000 and sha(path)==package['zip_sha256']
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==13
        assert all(Path(n).name==n for n in z.namelist())
        assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==package['files_sha256']
    for name in ('FinalAgent','MirrorAgent'):extract_zip(path,repo/name,package['files_sha256'],package['zip_sha256'])
    observed={name:{p.name:sha(p) for p in (repo/name).iterdir() if p.is_file()} for name in ('FinalAgent','MirrorAgent','FinalL50')}
    assert observed['FinalL50']==spec['cpu_binding']['c0_members']
    save(out/'zip_installed.json',dict(status='passed',arm=job['arm'],zip_sha256=sha(path),zip_bytes=path.stat().st_size,installed_from_actual_zip=True,packages=observed,paths={n:str(repo/n) for n in observed}))
