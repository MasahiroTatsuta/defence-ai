"""全32戦の確定票と小さいレビューZIP。全原票本体は実験dirへ保持。"""
from datetime import datetime,timezone
import hashlib,json,subprocess,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp


def main():
 assert not (HERE/'completion.json').exists()
 c=read(HERE/'independent_check.json');assert c['status']=='passed' and c['native_matches']==12 and c['resource_matches']==20
 b=read(HERE/'budget.json');assert datetime.now(timezone.utc)<datetime.fromisoformat(b['stage_deadline_utc'])
 current_global=b['global_reserved_bytes']
 if (HERE/'external_retention_additions.json').exists():
  extra=read(HERE/'external_retention_additions.json');assert sha(ROOT/extra['budget_path'])==extra['budget_SHA256'];current_global=extra['global_reserved_bytes'];assert current_global<=b['retention_cap_bytes']
 parent=ROOT/'experiments/2026-11-13_g1-source';carry=read(HERE/'parent_carry_inventory.json')
 for n,pin in carry.items():assert sha(ROOT/n)==pin['sha256'] and (ROOT/n).stat().st_size==pin['bytes']
 monitored=[HERE/'live/state.json']+list((HERE/'runs').glob('*/live/state.json'))
 for f in monitored:
  s=read(f);pid=s.get('pid')
  if pid:
   command=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True).stdout
   assert not any(str(HERE/name) in command for name in ('control.py','follow.py')),(pid,command)
 support=read(HERE/'support_gate.json');mode=c['G1_modes'];source=read(parent/'source_completion.json');accepted=read(HERE/'all_cases_completion.json')['reports']
 proof='支持あり' if support['actual_INTERCEPT'] else '今回の範囲では未成立（探索を解放しない）'
 text=f'''# G1 native12戦・資源20戦 完了

Source655のAgent bytes・315テンソル・閾値・85seed予約を維持し、native12＋資源20の全32戦を回収・独立検査した。採用32戦error0。
**これは動作/資源診断。性能改善は未確認、提出選択は同一R0を維持する。**

## 実行と実測

- nativeはR0先頭通常/計測1対→全回収→G1先頭1対→全回収→両色/selfの残8戦。資源はB26赤/A25青の先頭4戦→全回収→残16戦へ進めた。
- 全NotebookはCPU4以下/offline/private/Python3.10/torch2.7.0/v1.2.0の9wheel実bytesに固定。3秒/7.5GiBを緩めず、warmupなしの生成＋初回も検査した。
- 最大行動 {c['max_action_seconds']:.9f}秒、生成＋初回 {c['max_creation_plus_first_action_seconds']:.9f}秒、RSS {c['peak_RSS_bytes']}bytes。
- 両側全入力の通常/計測64 replay chainでNN行動・logits・hidden・RNG・maskが厳密一致。外部loggerは元deploy/apply/snapshotを各1回だけ呼び、追加NN/射撃ゲート評価は0。
- 幾何/役割/状態をSource参照実装をimportしない別計算で{c['independent_geometry_state_calls']}呼出し照合。{c['team_frames_checked']}チーム時刻で担当不一致0・同時複数介入0。両色の実turn変更は {c['actual_turn_changes_by_team']}。
- 自機MWS {c['self_MWS_calls']}呼出し（うちguard警報{c['guard_self_MWS_calls']}）ですべてNNturnを保ち、元R0回避を優先した。guard警報0の場合、その条件のlive支持は欠測として残し、Source655のCPU契約検査と区別する。
- 実INTERCEPTは {mode.get('INTERCEPT',0)}呼出し/{len(c['INTERCEPT_cases'])}戦、{proof}。modeの観察を勝敗改善と読み替えない。
- 初回G1の回収後、OS間libmの丸めで派生max角度誤差が約7e-18だけ異なり、Hostの検査票同値判定が停止した。原票/旧判定を保持し、その派生値だけ1e-15以内で照合するHost修正を行った。行動/NN/hidden/RNGの厳密比較と元のbody2e-11/last-action5e-7上限は不変、再対戦/CPU retry消費0。
- 公式Sを60桁Decimalで再計算し最大差 {c['independent_Decimal_score_max_abs_error']}。seedはnative3/資源10の計13枠、初期物理と対のCPU条件を照合した。旧/性能標本へ合算しない。

G1 mode集計: `{mode}`。元R0/半減の保存軌跡上INTERCEPT0と今回の新しい飛行を別標本として扱う。

## 原票・予算

全{c['raw_files']}原票/{c['raw_bytes']}bytesをSHA再検査した。[全原票SHA](all_originals_sha256.json)、[各戦](case_summary.json)、[独立検査](independent_check.json)、[成立範囲](support_gate.json)。
資源2jobは、未計測のH4/BenchMark相手Policy出力を同形式で読んだpost-match検査器の型エラーで中断した。Agent/recorder/NNは変更せず、計測対象のActorだけをjoinする検査器修正を行った。
完走して全検査済みの2対4戦を親error jobから独立確定し、対の揃わなかったH4赤/BM赤の旧R0各1戦は主集計へ加算しない。未着手8戦を通常continuation、H4赤/BM赤のR0/G1計4戦を予約済み1回のretry jobで同CPUに揃えた。
全原票・親job error状態・旧検査器を保持し、得点で採用試合を選んでいない。実完走{c['physical_completed_matches']}戦、主32戦以外{c['extra_completed_not_in_primary']}戦は別保持。CPU retryは1job/4戦（既実行の重複は2戦）で元最大8戦以内。normal Resource旧86MiBから旧失敗原本16＋Resource0 18＋通常継続34=68MiBへ別精算し、retry36MiBと全320MiB/元期限を維持した。
管理用complete-prefixを誤って起動した665は、Notebook予算0秒で試合開始前に停止。全12原票119971bytesを2MiB上界の別回収contextで回収し、元execution/POST lockは変更していない。scheduler/launcher両方へ管理グループ起動拒否を追加。追加2MiBを未使用normal resource枠から充当し、normal70MiB/旧86MiB内・全320MiB/元期限は不変。665の実対戦0を主32戦へ加算しない。
途中jobをsuccessへ書き換えず、complete済みの対だけを証拠付きで確定した。継続の追加1POSTは既存metadata/queue予算内、全pilotのPOST上限15（Source2＋native/resource13、うち管理グループ665は実対戦0）。attempt一覧は独立検査票に保持する。

前半320MiBの既存予約を継承し、全保持{current_global}bytes/16GiB（公開パッチ回収4MiBを別加算）、追加GPU/学習/Source公開/競技投稿0。
margin16MiBをレビューexportへ振り替えたが総予約を増やしていない。全原票本体をローカル実験dirへ保持し、レビューZIPはコード・全SHA一覧・小さい検査票・G1候補・選択R0を含む。
元絶対期限 {b['original_deadline_utc']}、前半段階期限 {b['stage_deadline_utc']} は不変。GPU旧込み73986.009秒/22h。

## 未確認と次工程

実ZIP7と探索160/独立追試360は未実行。G1候補をready扱いせず、submissions/Desktopの既存R0を変更しない。
1.5倍の最大case {1.5*c['max_case_bytes']:.0f}bytesが性能側の厳しい2MiB上限へ収まるか: {support['strict_performance_2MiB_case_cap_1_5x_supported']}。
全67h工程は元期限に収まらず未解放。迎撃成立だけで採用せず、B26/A25両相手正2SE・片側p<=.025・色別悪化なしと独立360戦を維持する。
666はH4青/BM青の4戦完走後、C0読込み補助c0_reference.pyの同梱漏れで停止した。旧原票と完走2対4戦を独立確定し、既存検証済みhelperを同一SHAで追加、未着手C0赤青×R0/G1の4戦だけ通常continuationで実行した。retry追加0/同カード再試行0。666保持8MiB＋C0通常18MiBへ旧通常34MiBを別精算し、normal resource62MiB/旧86MiB内、全320MiB/元期限を維持する。
次はこの新しい資源実測で全工程票を再計算する。時計/保持を変更する場合は旧票を保持した新しい具体案が必要で、今回の完了済みcontrollerを再起動しない。

新工程のcontrol/SSE/caffeinateは終了。旧494/495の別script監視とCPU2予約は継続する。
'''
 (HERE/'result.md').write_text(text)
 save(HERE/'watch_final_state.json',dict(status='all_native_resource_monitors_closed',at=stamp(),legacy_CPU494_495_still_separate=True,model_normal_wait_timer_wakeups=False))
 files={}
 for f in HERE.glob('*.py'):files['code/'+f.name]=f
 for f in (HERE/'helpers').glob('*.py'):files['code/helpers/'+f.name]=f
 for f in HERE.glob('*.json'):
  if f.name not in ('completion.json','artifact_manifest.json','git_receipt.json'):files['metadata/'+f.name]=f
 for name in ('result.md','README.md','seed_audit.json.gz','g1_native_helpers.zip'):files['study/'+name]=HERE/name
 for f in (HERE/'before_virtual_group_fix').glob('*'):
  if f.is_file():files['before_virtual_group_fix/'+f.name]=f
 for f in (HERE/'instrument_v2').rglob('*'):
  if f.is_file() and f.suffix in ('.py','.json','.zip'):files['instrument_v2/'+str(f.relative_to(HERE/'instrument_v2'))]=f
 for f in (HERE/'instrument_v1').rglob('*'):
  if f.is_file() and f.suffix in ('.py','.json','.zip'):files['instrument_v1/'+str(f.relative_to(HERE/'instrument_v1'))]=f
 for f in (HERE/'host_verify_before_float_fix').glob('*'):
  if f.is_file():files['host_fix_history/'+f.name]=f
 for f in (HERE/'runs').glob('*/recovery_done_original_mismatch.json'):files['host_fix_history/'+f.parent.name+'/'+f.name]=f
 patch=ROOT/'experiments/2026-11-13_public-latest-patch'
 if (patch/'completion.json').exists():
  for n in ('result.md','summary.json','verification.json','comparison.json','completion.json'):files['latest_public_patch/'+n]=patch/n
 for name in ('source_completion.json','candidate_manifest.json','seed_binding.json','g1_source.zip'):files['parent/'+name]=parent/name
 files['candidate/G1_candidate.zip']=parent/'G1_candidate.zip'
 files['selected_R0/learnerr0_v120_20261112_ready.zip']=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
 for jobid,r in accepted.items():
  out=Path(r['output_root']);files['proofs/'+jobid+'/environment.json']=out/'environment.json'
  for chk in r['checks']:
   card=chk['card']['card_id'];d=out/'matches'/card
   for n in ('card.json','check.json','g1_check.json','metrics.json','stream_manifest.json','g1_probe_manifest.json','replay.json','timing.json','initial_physics.json','0/validation_results.json'):
    files['proofs/'+jobid+'/'+card+'/'+n]=d/n
 members={n:dict(bytes=f.stat().st_size,sha256=sha(f)) for n,f in files.items()}
 target=HERE/'artifacts/G1_native12_resource20_20261113_review.zip';target.parent.mkdir(exist_ok=True)
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for n,f in sorted(files.items()):z.write(f,n)
  z.writestr('members_sha256.json',json.dumps(members,ensure_ascii=False,indent=2)+'\n')
  z.writestr('REVIEW_README.txt','G1 native12＋資源20のレビューです。全原票本体は実験dir/Kaggle保存版へ保持し、全SHA一覧を同梱します。\n外側ZIPは競技投稿用ではありません。性能/実ZIP7未検証のためG1をready扱いせず、提出選択は同梱R0を維持します。\n')
 assert target.stat().st_size<=b['new_review_ZIP_cap_bytes']
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for n,pin in members.items():assert len(z.read(n))==pin['bytes'] and hashlib.sha256(z.read(n)).hexdigest()==pin['sha256']
 save(HERE/'artifact_manifest.json',dict(path=str(target.relative_to(ROOT)),sha256=sha(target),bytes=target.stat().st_size,members=len(members)+2,
  all_members_SHA_rechecked=True,full_originals_in_review=False,all_originals_SHA_index_included=True,candidate_and_selected_R0_included=True,competition_submission_zip=False))
 actual=sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file());assert actual+b['parent_actual_bytes']<=b['pilot_total_bytes']
 assert datetime.now(timezone.utc)<datetime.fromisoformat(b['stage_deadline_utc'])
 save(HERE/'completion.json',dict(status='G1_native12_resource20_completed_verified_exported',at=stamp(),native_matches=12,resource_matches=20,errors_in_accepted32=0,
  Source655_Agent_unchanged=True,seed_slots_used=13,new_GPU_seconds=0,learning=0,competition_submission=0,performance_samples_added=0,selected='unchanged_R0',
  global_reserved_bytes=current_global,actual_child_bytes=actual,actual_parent_source_bytes=b['parent_actual_bytes'],all_originals_SHA256=sha(HERE/'all_originals_sha256.json'),
  artifact_manifest_SHA256=sha(HERE/'artifact_manifest.json'),verification_receipt_pins={n:sha(HERE/n) for n in ('independent_check.json','support_gate.json','all_cases_completion.json','seed_binding.json','seed_prePOST_closure.json','watch_final_state.json','budget.json')},
  support=support,stage_deadline_utc=b['stage_deadline_utc'],original_deadline_utc=b['original_deadline_utc']))
 print(json.dumps(read(HERE/'artifact_manifest.json'),ensure_ascii=False))

if __name__=='__main__':main()
