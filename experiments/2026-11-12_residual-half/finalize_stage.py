"""Independent full-raw audit and bounded review ZIP after real native completion."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,re,zipfile
from common import HERE,ROOT,read,save,sha,stamp
from canonical_package import make

def total(p):return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())

def main():
 completion=read(HERE/'completion.json');assert completion['status']=='half_Source_seed_native12_all_recovered_verified'
 candidate=read(HERE/'candidate_binding.json');parent=read(HERE/'parent_candidate_binding.json')
 with zipfile.ZipFile(candidate['path']) as z:members={n:z.read(n) for n in z.namelist()};assert z.testzip() is None
 with zipfile.ZipFile(parent['path']) as z:old={n:z.read(n) for n in z.namelist()}
 assert members['model.pth']==old['model.pth'] and hashlib.sha256(members['model.pth']).hexdigest()==parent['model_sha256']
 assert sorted(n for n in members if members[n]!=old[n])==['checkpoint.json','residual_model.py']
 assert members['residual_model.py']==old['residual_model.py'].replace(b'LOGIT_BOUND = 0.5',b'LOGIT_BOUND = 0.25')
 assert make(members)==Path(candidate['path']).read_bytes()
 inventories=[];rows=[];cold=[];source_bytes=native_bytes=retry_bytes=0;review={}
 for attempt in sorted((HERE/'comparison_runs').iterdir()):
  if not (attempt/'job01/post_once.lock').exists():continue
  assert (attempt/'recovery_done.json').exists(),'started attempt not fully recovered'
  receipt=read(attempt/'recovery_done.json');assert receipt['status']=='all_raw_independently_verified'
  job=read(attempt/'job.json');arc=attempt/'job01/recovered';inv=read(arc/'inventory.json')
  assert set(inv)=={str(f.relative_to(arc)) for f in arc.rglob('*') if f.is_file() and f.name!='inventory.json'}
  for name,pin in inv.items():assert sha(arc/name)==pin['sha256'] and (arc/name).stat().st_size==pin['bytes']
  assert sha(arc/'inventory.json')==receipt['inventory_sha256']
  assert total(attempt)<=job['all_raw_cap_bytes']
  if job['serial']>1:retry_bytes+=total(attempt)
  elif job['phase']=='contract':source_bytes+=total(attempt)
  else:native_bytes+=total(attempt)
  if job['serial']==1:rows.extend(receipt['verified_rows'])
  inventories.append(dict(attempt=str(attempt),phase=job['phase'],serial=job['serial'],files=len(inv),bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=sha(arc/'inventory.json')))
  # Full raw stays local. Review carries exact inventories and all diagnostic/result proofs.
  for f in [arc/'inventory.json',attempt/'recovery_done.json',attempt/'job.json',attempt/'spec.json']:
   review[str(f.relative_to(ROOT))]=f.read_bytes()
  for f in (arc/'files').rglob('*.json'):
   if job['phase']=='native' and job['serial']==1 and f.name=='check.json':cold.extend(read(f)['creation_plus_first_action'].values())
   if f.name in ('check.json','replay.json','metrics.json','half_contract.json','source_manifest_half.json','extension_binding.json','summary.json','timing.json','job_timing.json'):
    review[str(f.relative_to(ROOT))]=f.read_bytes()
 assert len(rows)==12 and len({r['card_id'] for r in rows})==12
 assert all(r['verified'] and r['error'] is None and r['max_action_seconds']<=3 and r['peak_rss_bytes']<=7.5*1024**3 for r in rows)
 assert read(HERE/'seed_audit_summary.json')['status']=='passed' and read(HERE/'seed_range_supplement.json')['status']=='passed'
 reserved=set(read(HERE/'seed_binding.json')['reserved_ranges']['native']);assert {r['seed'] for r in rows}==reserved
 result=dict(status='independent_fixed_weight_and_all_raw_native12_passed',at=stamp(),inventories=inventories,
  raw_files=sum(r['files'] for r in inventories),raw_bytes=sum(r['bytes'] for r in inventories),native_matches=12,
  max_action_seconds=max(r['max_action_seconds'] for r in rows),max_creation_plus_first_action_seconds=max(cold),peak_rss_bytes=max(r['peak_rss_bytes'] for r in rows),
  candidate_sha256=candidate['zip_sha256'],model_sha256=candidate['model_sha256'],exact_one_coefficient_change=True,
  Source=read(HERE/'source_binding.json'),new_GPU=0,new_training=0,performance_samples_added=0,performance_improvement_confirmed=False)
 save(HERE/'independent_check.json',result)
 report=f'''# 半減候補のSource固定・seed監査・native検証

**CPU契約検査とnative12戦の全回収・独立検査を完了。** 正式選択はR0を維持し、半減候補の性能改善は未確認。
半減候補ZIPは `{candidate['zip_sha256']}`、重み339テンソルのファイルSHAは `{candidate['model_sha256']}`。
重み・gate・critic・contextは変更せず、補正上限0.5→0.25とcheckpointの来歴だけを変更した。

## 実行・検証結果

- private CPU Source: **{result['Source']['kernel_ref']} v1**。保存版の全API出力・実Notebook・Input・image・offlineを照合済み。
- CPU契約: 94保存観測すべてで補正が厳密に半分になり、gate/context/hidden/target/mask/critic/RNGは一致。base315を含む全339テンソルの不変とCPU strict loadを確認。最大補正0.2314818501。
- 新規native: B26/H4/C0×赤青×R0/半減候補の**12完走・error0**。先頭2戦の全回収検査後に後続10戦を実行。
- 全件の通常/計測replayでaction/NN/hidden/RNG一致。全観測は可逆XZ保存。公式CPU4/offline・行動3秒・RSS7.5GiBを維持。
- 最大公式行動 **{result['max_action_seconds']:.9f}秒**、生成＋初回 **{result['max_creation_plus_first_action_seconds']:.9f}秒**、最大RSS **{result['peak_rss_bytes']}bytes**。
- 全attemptの原票 **{result['raw_files']}ファイル/{result['raw_bytes']}bytes**を独立に全SHA再照合。新GPU・学習・性能標本加算・競技投稿は0。

実行器は`control.py`、全回収票は`completion.json`、独立再検査は`independent_check.json`。
native12は疎通/測定中立性の検査であり、平均得点の改善認定に使わない。

## seed監査と失敗原票

保存設定123,230ファイルとZIP内10,610項目を監査、native/resource/exploration/confirmation/ZIPの84seedを予約。
最初の監査は配布ZIP内の説明用schema2件をJSONとして読めず停止。失敗した監査票を`seed_audit_failed_001/`へ保持した。
両ファイルの唯一のseed行が`"seed": int`という型説明であることを内容とSHAで識別し、全123,230ファイルを再SHA照合した。
監査中に変化した6件の運用JSONも再解析し、設定seedの重複0を確認。Notebookの埋込gzip JSON/Pythonとrange宣言も追加検査済み。
`seed_binding.json`、`seed_audit_summary.json`、`seed_range_supplement.json`が正本。元台帳は変更していない。

## 予算・残る工程

着手時には前の55h40m全工程票が期限外だったため、今回の検証段階を15h/保持140MiB/GPU0へ切り出した。
旧未開始追試1502MiBを新票で再配分し、全保持予約15,724,483,313bytes/16GiB。旧予算・原本・失敗を保持。
今回段階の早い期限は`clock.json`、元の全研究期限は**11/14 11:57:41 JST**で不変。

後続73job/547戦の候補・Source・seed対応を`next_comparison_plan.json`へ準備した。
retry最大1件/全job lease最大4.5hとする残44h40mの代替予算は`next_design.md`と`next_budget_recheck.json`。
最遅着手は11/12 15:17:41 JST。新資源20の1.5倍予測・後続実行器の凍結検査・live/Input確認が未了で、性能は未起動。
native完了時点の期限判定は同票を参照し、成立しなくなった票でPOSTしない。

成果review ZIPは`final_artifact.json`。CPU検査済みの半減候補、コード、seed/予算票、全原票inventory、native/replay検査票を含む。
全観測streamと完全seed監査mapはローカル原本へ保持し、reviewにはSHAを含める。提出ZIPと取り違えない。
'''
 (HERE/'result.md').write_text(report)
 budget=read(HERE/'budget.json');parts=budget['components_bytes']
 assert source_bytes<=parts['source_contract'] and native_bytes<=parts['native12'] and retry_bytes<=parts['retry_all_attempts']
 for f in [*HERE.glob('*.py'),*HERE.glob('*.md'),*HERE.glob('*.json'),*HERE.glob('native_helpers/*.py')]:
  if f.name in ('api_rate.json','terminal_cache.json','final_artifact.json','git_receipt.json'):continue
  review[str(f.relative_to(ROOT))]=f.read_bytes()
 review[str(Path(candidate['path']).relative_to(ROOT))]=Path(candidate['path']).read_bytes()
 manifest=dict(status='CPU_qualified_candidate_review_not_adopted',full_raw_local_only=True,
  full_seed_audit_maps_local_only=True,performance_improvement_confirmed=False,members={n:dict(bytes=len(d),sha256=hashlib.sha256(d).hexdigest()) for n,d in review.items()})
 review['REVIEW_MANIFEST.json']=(json.dumps(manifest,indent=2)+'\n').encode()
 for data in review.values():
  assert not re.search(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:ghp_|github_pat_|sk-proj-)[A-Za-z0-9_]{16,}|[?&](?:X-Goog-Signature|X-Amz-Signature|access_token)=',data),'secret-shaped content; do not export'
 dest=HERE/'artifacts/residual_half_Source_seed_native_20261112.zip';dest.parent.mkdir(exist_ok=True)
 with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for name,data in sorted(review.items()):z.writestr(name,data)
 with zipfile.ZipFile(dest) as z:
  assert z.testzip() is None and len(z.namelist())==len(review)
  for name,data in review.items():assert z.read(name)==data
 assert total(HERE/'candidate')+total(HERE/'artifacts')<=parts['review_and_export']
 meta=total(HERE)-total(HERE/'comparison_runs')-total(HERE/'candidate')-total(HERE/'artifacts')
 assert meta+65536<=parts['metadata']
 save(HERE/'final_artifact.json',dict(status='Source_seed_native12_verified_review_exported',at=stamp(),path=str(dest),bytes=dest.stat().st_size,sha256=sha(dest),members=len(review),
  source_raw_bytes=source_bytes,native_raw_bytes=native_bytes,retry_raw_bytes=retry_bytes,metadata_actual_upper_bytes=meta+65536,
  actual_stage_retention_upper_bytes=total(HERE)+65536,reserved_stage_bytes=budget['total_new_reserved_bytes'],
  CPU_qualified_candidate_sha256=candidate['zip_sha256'],model_weights_unchanged=True,performance_improvement_confirmed=False,competition_submission=False))
 print(json.dumps(read(HERE/'final_artifact.json'),indent=2))

if __name__=='__main__':main()
