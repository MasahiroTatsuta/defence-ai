"""本学習全回収後、固定採択チェックポイントだけを実提出ZIPへ束縛。stdlibのみ。"""
from pathlib import Path
import hashlib,json,shutil,zipfile

ARMS=('R0','Ctrain','O1_raw')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def generate(source_zip,main_root,output,provenance):
    output=Path(output);output.mkdir(exist_ok=False)
    source_zip,main_root=Path(source_zip),Path(main_root)
    if sha(source_zip)!='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13':raise ValueError('fixed R0 ZIP differs')
    report=read(main_root/'native_verification.json')
    if sha(main_root/'native_verification.json')!=provenance['native_verification_sha256'] or report['status']!='passed' or report['mode']!='main':raise ValueError('main verification differs')
    with zipfile.ZipFile(source_zip) as z:
        if z.testzip() or len(z.infolist())!=13 or len(set(z.namelist()))!=13 or any(Path(n).name!=n for n in z.namelist()):raise ValueError('fixed flat ZIP required')
        baseline={n:z.read(n) for n in z.namelist()};headers=z.infolist();comment=z.comment
    arms={}
    for arm in ARMS:
        target=output/(arm+'.zip');members=dict(baseline)
        if arm=='R0':shutil.copyfile(source_zip,target)
        else:
            pin=report['arms'][arm];path=main_root/pin['checkpoint']
            if not path.resolve().is_relative_to(main_root.resolve()) or sha(path)!=pin['checkpoint_sha256'] or pin['strict_cpu_load'] is not True:raise ValueError('selected weight differs')
            members['model.pth']=path.read_bytes()
            members['checkpoint.json']=(json.dumps(dict(sha256=pin['checkpoint_sha256'],arm=arm,source='O1_raw fixed three-hour training',checkpoint=pin['checkpoint'],model_sha256=pin['checkpoint_sha256'],native_verification_sha256=provenance['native_verification_sha256'],main_kernel_ref=provenance['kernel_ref'],adopted=False,performance_verified=False),ensure_ascii=False,indent=2)+'\n').encode()
            with zipfile.ZipFile(target,'x') as z:
                z.comment=comment
                for h in headers:z.writestr(h,members[h.filename])
        with zipfile.ZipFile(target) as z:
            if z.testzip() or set(z.namelist())!=set(baseline):raise ValueError('candidate CRC/member mismatch')
            for n in baseline:
                if n not in ('model.pth','checkpoint.json') and z.read(n)!=baseline[n]:raise ValueError('change outside theta/metadata')
            pins={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
        if target.stat().st_size>=64000000:raise ValueError('ZIP cap')
        arms[arm]=dict(zip_sha256=sha(target),zip_bytes=target.stat().st_size,members_sha256=pins)
    result=dict(status='verified_main_candidates',arms=arms,provenance=provenance,only_model_and_checkpoint_metadata_changed=True,performance_samples_added=0,adopted=False)
    save(output/'candidate_input_manifest.json',result)
    return result
