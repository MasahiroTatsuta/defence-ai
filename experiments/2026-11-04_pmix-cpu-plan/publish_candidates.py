"""独立検査済み2群のθだけを固定R0 ZIPへ入れたCPU比較用候補。"""
from pathlib import Path
import hashlib,json,shutil,zipfile
ARMS=('R0','Ctrain','Pmix')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def generate(source_zip,main_roots,output,provenance):
 output=Path(output);output.mkdir(exist_ok=False);source_zip=Path(source_zip)
 if sha(source_zip)!='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13':raise ValueError('fixed R0 ZIP differs')
 # テストの合成combined報告にも対応。実行時は独立した2つの保存版を参照する。
 roots={a:Path(main_roots[a]) for a in ('Ctrain','Pmix')} if isinstance(main_roots,dict) else {a:Path(main_roots) for a in ('Ctrain','Pmix')}
 reports={}
 for a,root in roots.items():
  report=read(root/'native_verification.json');pin=provenance.get('native_verification_sha256_by_arm',{}).get(a,provenance.get('native_verification_sha256'))
  if sha(root/'native_verification.json')!=pin or report['status']!='passed' or report['mode']!='main' or a not in report['arms']:raise ValueError('main report differs')
  reports[a]=report
 with zipfile.ZipFile(source_zip) as z:
  if z.testzip() or len(z.namelist())!=13 or len(set(z.namelist()))!=13 or any(Path(n).name!=n for n in z.namelist()):raise ValueError('fixed flat ZIP required')
  baseline={n:z.read(n) for n in z.namelist()};headers=z.infolist();comment=z.comment
 arms={}
 for a in ARMS:
  target=output/(a+'.zip');members=dict(baseline)
  if a=='R0':shutil.copyfile(source_zip,target)
  else:
   root=roots[a];pin=reports[a]['arms'][a];path=(root/pin['checkpoint']).resolve()
   if not path.is_relative_to(root.resolve()) or sha(path)!=pin['checkpoint_sha256'] or pin['strict_cpu_load'] is not True:raise ValueError('selected weight differs')
   members['model.pth']=path.read_bytes();members['checkpoint.json']=(json.dumps(dict(sha256=pin['checkpoint_sha256'],arm=a,source='Pmix fixed three-hour training',checkpoint=pin['checkpoint'],model_sha256=pin['checkpoint_sha256'],native_verification_sha256=sha(root/'native_verification.json'),main_kernel_ref=provenance.get('kernel_refs_by_arm',{}).get(a,provenance.get('kernel_ref')),adopted=False,performance_verified=False),ensure_ascii=False,indent=2)+'\n').encode()
   with zipfile.ZipFile(target,'x') as z:
    z.comment=comment
    for h in headers:z.writestr(h,members[h.filename])
  with zipfile.ZipFile(target) as z:
   if z.testzip() or len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!=set(baseline):raise ValueError('candidate ZIP differs')
   if any(z.read(n)!=baseline[n] for n in baseline if n not in ('model.pth','checkpoint.json')):raise ValueError('change outside theta/metadata')
   pins={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
  if target.stat().st_size>=64000000:raise ValueError('ZIP cap')
  arms[a]=dict(zip_sha256=sha(target),zip_bytes=target.stat().st_size,members_sha256=pins)
 result=dict(status='verified_main_candidates',arms=arms,provenance=provenance,only_model_and_checkpoint_metadata_changed=True,performance_samples_added=0,adopted=False);save(output/'candidate_input_manifest.json',result);return result
