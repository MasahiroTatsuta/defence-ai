"""固定Inputから最終ZIPと同一bytesを再現し、そのZIPを実際に展開する。"""
import hashlib
from pathlib import Path
import zipfile
from pool_data import read,save,sha,selected_checkpoint,verify_binding
from artifacts import extract_zip

def install(out,repo,spec,job):
    out,repo=Path(out),Path(repo);arm=job['arm'];package=spec['packages'][arm]
    binding=spec['cpu_binding'];verify_binding(binding)
    base=repo/'FinalL50'
    files={p.name:p.read_bytes() for p in base.iterdir() if p.is_file()}
    assert {n:hashlib.sha256(b).hexdigest() for n,b in files.items()}==binding['c0_members']
    files['model.pth']=selected_checkpoint(binding['trained'][arm]).read_bytes()
    import json
    files['checkpoint.json']=(json.dumps(binding['trained'][arm]['checkpoint'],sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()
    assert {n:hashlib.sha256(b).hexdigest() for n,b in files.items()}==package['files_sha256']
    path=out/'submission'/package['name']
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_STORED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,date_time=(2026,10,17,0,0,0));info.compress_type=zipfile.ZIP_STORED
            info.create_system=3;info.external_attr=0o100644<<16;z.writestr(info,data)
    assert sha(path)==package['zip_sha256'] and path.stat().st_size==package['zip_bytes']<=64000000
    for name in ('FinalAgent','MirrorAgent'):extract_zip(path,repo/name,package['files_sha256'],package['zip_sha256'])
    save(out/'zip_installed.json',dict(status='passed',arm=arm,zip_sha256=sha(path),zip_bytes=path.stat().st_size,
        installed_from_actual_zip=True,packages={name:{p.name:sha(p) for p in (repo/name).iterdir() if p.is_file()}
            for name in ('FinalAgent','MirrorAgent','FinalL50')},paths={n:str(repo/n) for n in ('FinalAgent','MirrorAgent','FinalL50')}))

if __name__=='__main__':
    import sys
    out=Path(sys.argv[1]);install(out,Path(sys.argv[2]),read(out/'campaign.json'),read(out/'job.json'))
