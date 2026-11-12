"""All-output SHA, independent Decimal statistics, actual ZIP export and review."""
from datetime import datetime,timezone
from decimal import Decimal,localcontext
from pathlib import Path
import hashlib,json,shutil,zipfile
from common import HERE,ROOT,read,save,sha,stamp
from comparison_statistics import evaluate

def total(p):return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())

def finalize():
 selected=read(HERE/'selection.json')['selected'];candidate=read(HERE/'candidate_binding.json');inventories=[];by_phase={};retry_bytes=0
 for attempt in sorted((HERE/'comparison_runs').iterdir()):
  if not (attempt/'job01/post_once.lock').exists():continue
  receipt=read(attempt/'recovery_done.json');assert receipt['status']=='all_raw_independently_verified'
  job=read(attempt/'job.json');arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json')
  assert set(inventory)=={str(f.relative_to(arc)) for f in arc.rglob('*') if f.is_file() and f.name!='inventory.json'}
  for name,pin in inventory.items():assert sha(arc/name)==pin['sha256'] and (arc/name).stat().st_size==pin['bytes']
  assert sha(arc/'inventory.json')==receipt['inventory_sha256'] and total(attempt)<=job['all_raw_cap_bytes']
  inventories.append(dict(attempt=str(attempt),phase=job['phase'],serial=job['serial'],files=len(inventory),bytes=sum(v['bytes'] for v in inventory.values()),inventory_sha256=sha(arc/'inventory.json')))
  if job['serial']>1:retry_bytes+=total(attempt)
  accepted=read(HERE/'comparison_accepted'/(job['id']+'.json'))
  if accepted['attempt']!=str(attempt):continue
  assert accepted['inventory_sha256']==sha(arc/'inventory.json')
  by_phase.setdefault(job['phase'],[]).extend(receipt['verified_rows'])
  for row in receipt['verified_rows']:
   hits=list((arc/'files').rglob(row['card_id']+'/0/validation_results.json'));assert len(hits)==1
   assert sha(hits[0])==row['raw_result_sha256']
   data=read(hits[0]);assert data['status']=='success' and len(data['details'])==1
   detail=next(iter(data['details'].values()));assert not any(detail.get(k) for k in ('error','red_error_message','blue_error_message'))
   assert detail['scores'][row['color']]==row['score']
 assert len(by_phase['resource'])==20 and len(by_phase['selected_ZIP'])==7
 decimals={}
 for phase in ('exploration','confirmation'):
  if phase not in by_phase:continue
  rows=by_phase[phase];actual=evaluate(rows,phase);saved=read(HERE/(phase+'_gate.json'))
  assert actual['contrasts']==saved['contrasts'] and actual['color_safety']==saved['color_safety'] and actual['passed']==saved['passed']
  score={(r['seed'],r['opponent'],r['color'],r['variant']):Decimal(str(r['score'])) for r in rows}
  seeds=sorted({r['seed'] for r in rows});checks={}
  with localcontext() as ctx:
   ctx.prec=60
   for op in ('B26','A25'):
    x=[sum(score[s,op,c,'SwitchResidual']-score[s,op,c,'R0'] for c in ('Red','Blue'))/2 for s in seeds]
    mean=sum(x)/len(x);se=(sum((v-mean)**2 for v in x)/(len(x)-1)/len(x)).sqrt()
    ref=saved['contrasts'][op];assert abs(float(mean)-ref['mean'])<1e-12 and abs(float(se)-ref['se'])<1e-12
    checks[op]=dict(n=len(x),mean=str(mean),se=str(se))
  decimals[phase]=checks
 if selected=='SwitchResidual':assert read(HERE/'exploration_gate.json')['passed'] and read(HERE/'confirmation_gate.json')['passed']
 budget=read(HERE/'budget.json');caps=budget['new_components_bytes']
 for phase,key in [('resource','resource_20'),('exploration','exploration_160'),('confirmation','confirmation_360'),('selected_ZIP','ZIP7')]:
  actual=sum(total(Path(r['attempt'])) for r in inventories if r['phase']==phase and r['serial']==1);assert actual<=caps[key]
 assert retry_bytes+total(HERE/'comparison_prepost_failures')<=caps['additional_retry']
 raw=dict(status='all_attempts_and_raw_scores_verified',at=stamp(),inventories=inventories,raw_files=sum(r['files'] for r in inventories),raw_bytes=sum(r['bytes'] for r in inventories),counts={k:len(v) for k,v in by_phase.items()},independent_Decimal_statistics=decimals)
 save(HERE/'independent_check.json',raw)
 source=Path(candidate['path']) if selected=='SwitchResidual' else ROOT/'submissions/learnerr0_v120_20261111_ready.zip'
 expected=candidate['zip_sha256'] if selected=='SwitchResidual' else '62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
 assert sha(source)==expected
 name='switchresidual_half_v120_20261112_ready.zip' if selected=='SwitchResidual' else 'learnerr0_v120_20261112_ready.zip'
 exports=[ROOT/'submissions'/name,Path.home()/'Desktop'/name]
 for target in exports:
  assert not target.exists() or sha(target)==expected
  if not target.exists():shutil.copy2(source,target)
  assert sha(target)==expected
 observations=by_phase['selected_ZIP'];result=f'''# 補正幅半減案・最終結果

最終選択: **{selected}**。資源20・条件付き固定比較・選択した実ZIP7戦を全回収/独立検査。
各段階の試合数は `{raw['counts']}`。原票{raw['raw_files']}ファイル/{raw['raw_bytes']}bytesを全SHA再照合。
新GPU/学習/競技投稿0。候補は重み339テンソルを変更せず、補正幅0.5→0.25だけを事前固定した。

探索/追試の採否は`exploration_gate.json`/`confirmation_gate.json`（実行済みの段階のみ）。両相手正2SE/p≤.025と色別負2SE禁止を維持し、各段階を合算しない。
独立Decimal再計算は`independent_check.json`。最大公式行動{max(r['max_action_seconds'] for r in observations):.9f}秒、最大RSS{max(r['peak_rss_bytes'] for r in observations)}bytes。

提出用ZIP: `{name}`、SHA `{expected}`、{source.stat().st_size}bytes。
submissionsとDesktopへ同一bytesを保存。改善確認済みは{selected=='SwitchResidual'}。公開ランキング点や未知相手での改善へ換算しない。
元の期限・GPU22h・保持16GiB・CPU3＋旧2予約を維持した。旧494/495は別監視を継続。
'''
 (HERE/'result.md').write_text(result)
 review={}
 for f in [*HERE.glob('*.py'),*HERE.glob('*.json'),*HERE.glob('*.md'),*HERE.glob('native_helpers/*.py')]:
  if f.name in ('api_rate.json','terminal_cache.json','final_artifact.json','git_receipt.json'):continue
  review[str(f.relative_to(ROOT))]=f.read_bytes()
 review['selected_submission.zip']=source.read_bytes();review['unadopted_or_adopted_half_candidate.zip']=Path(candidate['path']).read_bytes()
 manifest={n:dict(bytes=len(d),sha256=hashlib.sha256(d).hexdigest()) for n,d in review.items()};review['REVIEW_MANIFEST.json']=(json.dumps(manifest,indent=2)+'\n').encode()
 dest=HERE/'artifacts/half_residual_20261112_final_delivery.zip';dest.parent.mkdir(exist_ok=True)
 with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,d in sorted(review.items()):z.writestr(n,d)
 with zipfile.ZipFile(dest) as z:
  assert z.testzip() is None
  for n,d in review.items():assert z.read(n)==d
 assert dest.stat().st_size+sum(t.stat().st_size for t in exports)<=caps['exports']
 meta=total(HERE)-total(HERE/'comparison_runs')-total(HERE/'artifacts');assert meta+65536<=caps['metadata']
 save(HERE/'final_artifact.json',dict(status='selected_actualZIP7_verified_and_exported',at=stamp(),selected=selected,submission_paths=[str(t) for t in exports],submission_sha256=expected,review_path=str(dest),review_sha256=sha(dest),review_bytes=dest.stat().st_size,raw_files=raw['raw_files'],raw_bytes=raw['raw_bytes'],counts=raw['counts'],performance_improvement_confirmed=selected=='SwitchResidual',competition_submission=False))
 save(HERE/'completion.json',dict(status='all_pipeline_outputs_recovered_verified_and_exported',at=stamp(),selected=selected,artifact_sha256=sha(HERE/'final_artifact.json'),new_GPU=0,new_training=0))
 with (ROOT/'submissions/log.md').open('a') as log:log.write(f'\n2026-11-12 半減候補比較: {selected}、実ZIP7合格、{name}、SHA {expected}。競技投稿なし。\n')

if __name__=='__main__':finalize()
