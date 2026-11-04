"""既存の実ZIP検査済みR0を、明示的なfallbackとして新名で保存する。"""
import ast,hashlib,json,os,shutil,sys,zipfile
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=H.parent/'2026-11-02_pmix-live-backend'
sys.path.insert(0,str(ROOT));from kaggle_nb.gpu_reservation import booking_lock,ReservationError
sys.path.insert(0,str(LIVE));from common import save
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 source=ROOT/'submissions/learnerr0_e30_20261030_ready.zip';name='learnerr0_e30_20261102_fallback.zip'
 destinations=[ROOT/'submissions'/name,Path.home()/'Desktop'/name];proof=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/final_independent_verification.json'
 data=source.read_bytes();previous=json.loads(proof.read_bytes());expected='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
 if sha(data)!=expected or len(data)!=4538975 or previous.get('status')!='selected_zip_and_all_new_originals_independently_verified' or previous.get('zip',{}).get('sha256')!=expected or previous.get('prior_exact_zip_seven_reaudited')!=7:raise ReservationError('prior exact ZIP verification differs')
 members={}
 with zipfile.ZipFile(source) as z:
  names=z.namelist()
  if len(names)!=13 or len(set(names))!=13 or any('/' in n or '\\' in n for n in names) or z.testzip() is not None:raise ReservationError('ZIP flat/CRC differs')
  for n in names:
   payload=z.read(n);members[n]=sha(payload)
   if n.endswith('.py'):ast.parse(payload.decode(),feature_version=(3,10))
  api={x.name for x in ast.parse(z.read('__init__.py').decode(),feature_version=(3,10)).body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}
  if not {'getUserAgentClass','getUserAgentModelConfig','getUserPolicy','isUserAgentSingleAsset'}<=api:raise ReservationError('required submission API missing')
  if json.loads(z.read('checkpoint.json'))['sha256']!=members['model.pth']:raise ReservationError('checkpoint weight mismatch')
 for path in destinations:
  if not path.parent.is_dir():raise ReservationError('destination directory missing')
  if path.exists() and sha(path.read_bytes())!=expected:raise ReservationError('fallback destination already exists with different content')
 with booking_lock(LIVE):
  budget_path=LIVE/'budget.json';budget=json.loads(budget_path.read_bytes());extra=2*len(data)+2*1024**2
  if budget.get('approved') is not True or budget.get('retention_cap_bytes')!=16*1024**3:raise ReservationError('approved retention budget missing')
  if 'r0_fallback_reserved_bytes' not in budget:
   if budget['total_reserved_bytes']+extra>budget['retention_cap_bytes']:raise ReservationError('fallback copies exceed retention budget')
   previous_budget=LIVE/'budget_before_r0_fallback.json'
   with previous_budget.open('xb') as f:f.write(budget_path.read_bytes());f.flush();os.fsync(f.fileno())
   budget['r0_fallback_reserved_bytes']=extra;budget['total_reserved_bytes']+=extra;budget['remaining_bytes']=budget['retention_cap_bytes']-budget['total_reserved_bytes'];save(budget_path,budget)
  elif budget['r0_fallback_reserved_bytes']!=extra:raise ReservationError('fallback reservation differs')
  for dest in destinations:
   if not dest.exists():
    with dest.open('xb') as out:out.write(data);out.flush();os.fsync(out.fileno())
   if sha(dest.read_bytes())!=expected:raise ReservationError('fallback copy mismatch')
  receipt={'status':'existing_verified_r0_fallback_copied','at_utc':datetime.now(timezone.utc).isoformat(),'source':str(source),'submission_copy':str(destinations[0]),'desktop_copy':str(destinations[1]),'sha256':expected,'bytes':len(data),'members_sha256':members,'prior_independent_verification_sha256':sha(proof.read_bytes()),'prior_exact_zip_cpu_offline_matches_reaudited':7,'new_matches':0,'new_training':False,'competition_submission':False,'fallback_only':True,'retention_reserved_bytes':budget['total_reserved_bytes']}
  receipt_path=H/'r0_fallback_receipt.json'
  if receipt_path.exists():
   existing=json.loads(receipt_path.read_bytes())
   if existing.get('sha256')!=expected or existing.get('submission_copy')!=str(destinations[0]):raise ReservationError('existing fallback receipt differs')
  else:
   with receipt_path.open('x') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  log=ROOT/'submissions/log.md';marker='2026-11-02 Pmix待機中のR0 fallback ZIP'
  text=log.read_text()
  if marker not in text:
   with log.open('a') as f:f.write('\n**'+marker+'（未提出）**：`'+name+'`、13 flat/4,538,975 bytes/SHA256 `'+expected+'`、submissions/Desktop一致。従来の検証済みR0と同一bytes、既存CPU/offline 7戦の検査を継承。新しい対戦・学習・性能改善・公式投稿は0。Pmix研究は継続。詳細は `experiments/2026-11-02_pmix-gpu2-release/r0_fallback_receipt.json`。\n')
 print(json.dumps({'status':'existing_verified_r0_fallback_copied','sha256':expected,'submission_copy':str(destinations[0]),'desktop_copy':str(destinations[1]),'new_training':False,'new_matches':0},ensure_ascii=False))
if __name__=='__main__':main()
