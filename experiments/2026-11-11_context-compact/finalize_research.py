"""Audit new-study originals, explain the result, package a review ZIP and sync docs."""
import csv,hashlib,json,subprocess,zipfile
from pathlib import Path
from decimal import Decimal
from common import HERE,ROOT,read,save,sha,stamp
from diagnostic_report import report as diagnostic_report


def sync_github():
    files=[p for p in HERE.glob('*.json') if p.name not in ('api_rate.json','terminal_cache.json','final_git_receipt.json')]+[HERE/'result.md',HERE/'switch_diagnostics.csv',HERE/'handoff_before_completion.md',ROOT/'docs/HANDOFF.md',ROOT/'docs/decision_log.md',ROOT/'submissions/log.md']
    paths=[str(p.relative_to(ROOT)) for p in files]
    subprocess.run(['git','add','-f','--',*paths],cwd=ROOT,check=True)
    changed=subprocess.run(['git','diff','--cached','--quiet','--',*paths],cwd=ROOT)
    assert changed.returncode in (0,1)
    if changed.returncode:
        subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Complete residual research with independent comparison and actual ZIP export','--',*paths],cwd=ROOT,check=True)
    result=subprocess.run(['git','push','origin','HEAD:main'],cwd=ROOT,capture_output=True,text=True,timeout=60)
    save(HERE/'final_git_receipt.json',dict(at=stamp(),push_returncode=result.returncode,HEAD=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),raw_auth_or_error_output_saved=False))
    assert result.returncode==0,'final artifacts valid; GitHub sync needs repair'


def finish():
    final=read(HERE/'final_artifact.json');assert final['status']=='selected_actual_ZIP7_passed_exported'
    for name in final['paths']:assert sha(Path(name))==final['zip_sha256']
    receipt=HERE/'final_review_manifest.json'
    if receipt.exists():
        packaged=read(receipt)
        assert packaged['selected']==final['selected'] and packaged['submission_sha256']==final['zip_sha256']
        assert sha(Path(packaged['path']))==packaged['sha256']
        # A failed push can be retried without rewriting the completed result or ZIP.
        sync_github();return
    debit=read(HERE/'supplemental_budget.json');parent=Path(debit['parent'])
    assert sha(parent/'final_raw_audit.json')==debit['parent_raw_audit_sha256']
    references=[]
    roots=('bootstrap_runs','bootstrap_failures','native_runs','gpu_runs','gpu_failures','semantic_run','semantic_failures','comparison_runs')
    for name in roots:
        root=HERE/name
        for lock in root.rglob('post_once.lock'):
            assert (lock.parent/'recovered/inventory.json').exists(),'unrecovered started version: '+str(lock)
        for inventory in root.rglob('inventory.json'):
            if inventory.parent.name!='recovered':continue
            archive=inventory.parent;entries=read(inventory)
            assert set(entries)=={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p!=inventory}
            for n,pin in entries.items():assert sha(archive/n)==pin['sha256'] and (archive/n).stat().st_size==pin['bytes']
            references.append(dict(inventory=str(inventory.relative_to(HERE)),sha256=sha(inventory),files=len(entries),bytes=sum(v['bytes'] for v in entries.values())))
    audit=dict(status='all_new_study_started_versions_recovered_rechecked',at=stamp(),versions=references,
               raw_files=sum(r['files'] for r in references),raw_bytes=sum(r['bytes'] for r in references),
               parent_raw_audit_sha256=debit['parent_raw_audit_sha256'],parent_originals_retained=True,
               prior_unknown_494_495_excluded_and_still_reserved=True)
    save(HERE/'final_raw_audit.json',audit)
    diagnostics=diagnostic_report()
    fields=['phase','condition','calls','games','mean_gate','mean_absolute_logit_correction','max_absolute_logit_correction','mean_absolute_correction_by_head','centered_valid_bin_correction_by_head','max_valid_bin_logit_range_by_head']
    with (HERE/'switch_diagnostics.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for row in diagnostics['rows']:writer.writerow({k:json.dumps(row[k],ensure_ascii=False) if isinstance(row[k],(dict,list)) else row[k] for k in fields})
    main=read(HERE/'gpu_main_gate.json');checkpoint=read(Path(main['output_root'])/'checkpoint_verification.json')
    budget=read(HERE/'budget.json');gpu_upper=Decimal(budget['GPU_carried_seconds'])+Decimal(main['reported_epoch_GPU_seconds'])
    assert gpu_upper<=79200 and budget['total_reserved_bytes']<=16*1024**3
    summary=[]
    for phase in ('resource','exploration','confirmation','selected_ZIP'):
        path=HERE/(phase+'_completion.json')
        if path.exists():summary.append((phase,read(path)['matches']))
    lines=['# 状況依存残差研究・可逆圧縮後の比較結果','',f"選択は **{final['selected']}**。v1.2.0の実ZIP7戦に合格し、提出用ZIPをsubmissions/Desktopへ保存した。競技投稿は行っていない。",'',
           '初回資源20戦の記録1件で、容量の1.5倍予測が4MiBを超えた。初回研究の原本・R0検査済みZIPを保持し、packed観測の全行を欠損なく保存するXZ形式へ変更した。元の20原票を全行・dtype・順序・乱数状態まで可逆照合し、同じ固定候補/相手/seedの資源20戦を検査retry内で再実測した。追加GPU/学習は0。',
           '新旧の資源得点は性能比較へ加算しない。単一候補・探索160・独立追試360・実ZIP7、公式3秒/7.5GiB、1.5倍見積もり、case4MiB、全工程22h/16GiB/11月14日期限は維持した。','',
           '凍結R0の315テンソルとLSTMを保持し、合法なAgent観測から3成分gateと上限0.5の行動logit残差を学習した。追加学習対象は56,994パラメータ。標的選択は元のR0を維持する。',
           'R0自身も状況依存のNNであり、本研究はその上に小さな補正を追加した単一候補の検証である。','',
           f"GPU本学習の学習窓は7200秒、完走{main['completed_matches']}試合、保存候補の更新{checkpoint['selected_checkpoint']['optimizer_updates']}回。基準315テンソルの完全不変、実保存バッチの原版loss一致、CPU strict読込み、全相手/seed/教師/replayを検査した。",'',
           '| CPU段階 | 採用した完走数 |','|---|---:|']
    lines += [f'| {name} | {count} |' for name,count in summary]
    lines += ['', 'native12とGPU疎通8試合は実装・互換性の検査。資源20戦は資源予測用で、性能比較へ合算しない。失敗版や旧版標本も合算していない。','']
    for phase in ('exploration','confirmation'):
        path=HERE/(phase+'_gate.json')
        if not path.exists():continue
        gate=read(path);lines += [f"{phase}: seed単位{gate['seed_units']}、判定{'通過' if gate['passed'] else '未通過'}。同seedの赤青平均で候補−R0を比較した。",'',
             '| 相手 | 平均差 | SE | 片側Student p |','|---|---:|---:|---:|']
        for op,x in gate['contrasts'].items():lines.append(f"| {op} | {x['mean']:+.6f} | {x['se']:.6f} | {x['p']:.6g} |")
        lines += ['', '両相手の正2SE・片側p≤0.025と、色別の負2SE禁止を要求した。探索と独立追試を合算していない。','']
    forecast=read(HERE/'comparison_reforecast.json')
    if not forecast['performance_launch_ready']:
        lines += ['資源の1.5倍再予測が通らず、性能比較は起動していない。このため本候補の改善効果は未検証としてR0を選んだ。',str(forecast['gates']),'']
    elif final['selected']=='R0':lines += ['今回の試験では既定の改善条件を満たさず、R0を維持した。これは他の最適化手法や学習seedの上限を示す結果ではない。','']
    else:lines += ['今回の固定2相手に対する改善を独立追試で確認した。公開ランキング得点・未見相手集団への一般化は未測定。','']
    lines += ['状況別gate配分と補正強度は`switch_diagnostics.csv`へ保存した。元の実観測だけを読み、通常/計測replayの値と乱数不変を照合した。観測フレームは独立な性能標本ではなく、状況との関連から因果関係や攻撃/回避といったexpertの意味を断定しない。','',
              '学習時/CPU提出時のcriticキー順の差を検出し、実保存recipeで検証した順序を候補configへ保存した。JSON値の等価性だけではこの差を検出できない。','',
              f"GPU累計の保守加算は{gpu_upper}秒/79200秒、全工程保持予約は{budget['total_reserved_bytes']}bytes/16GiB。11月14日の元の期限・原本・旧失敗を保持した。",'',
              f"この研究の全原票は{audit['raw_files']}ファイル/{audit['raw_bytes']}bytesを再SHA照合。旧494/495の受付不明監視はこの完了判定へ含めず継続する。",'',
              f"提出用ZIP SHA256: `{final['zip_sha256']}`",'']
    (HERE/'result.md').write_text('\n'.join(lines))
    previous=HERE/'handoff_before_completion.md'
    if not previous.exists():previous.write_bytes((ROOT/'docs/HANDOFF.md').read_bytes())
    handoff=f"# 現在地・再開手順\n\n更新: {stamp()}。\n\n状況依存残差研究の最終選択: **{final['selected']}**。実ZIP7戦合格、競技投稿なし。\n\n正本: [結果](../experiments/2026-11-11_context-residual/result.md)、[最終ZIP](../experiments/2026-11-11_context-residual/final_artifact.json)、[全原票監査](../experiments/2026-11-11_context-residual/final_raw_audit.json)。\n\n実装/予算/使用枠指示の履歴は[RESUME](../experiments/2026-11-11_context-residual/RESUME.md)。Solでは使用枠の自主休止指定は解除済み。正常監視はscriptで行う。\n\nGPU保守累計{gpu_upper}秒/79200秒、保持予約16GiB内、元の絶対期限2026-11-14 02:57:41 UTCを維持。\n旧494/495は受付不明として別監視/CPU2予約を維持する。完了済みrunnerを再実行しない。\n\n以前の引き継ぎは[退避原本](../experiments/2026-11-11_context-residual/handoff_before_completion.md)に保持。\n"
    (ROOT/'docs/HANDOFF.md').write_text(handoff)
    decision=ROOT/'docs/decision_log.md';decision.write_text(f"**{stamp()} 状況依存残差研究の全工程完了**: {final['selected']}を選択、実ZIP7戦合格、競技投稿なし。GPU保守累計{gpu_upper}秒/22h。全新規原票{audit['raw_files']}ファイルを再SHA照合。正本はexperiments/2026-11-11_context-residual/result.md。\n\n"+decision.read_text())
    dest=HERE/'artifacts/context_residual_20261111_final_review.zip';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
    candidate=read(HERE/'candidate_binding.json');assert sha(Path(candidate['path']))==candidate['zip_sha256']
    members={'submission/'+Path(final['paths'][0]).name:Path(final['paths'][0]),'research_candidate/SwitchResidual_candidate.zip':Path(candidate['path'])}
    excluded={'api_rate.json','terminal_cache.json','gpu_quota_initial.json','cpu_verified_artifact_manifest.json','artifact_manifest.json'}
    for p in HERE.iterdir():
        if p.is_file() and p.name not in excluded and p.suffix in ('.py','.md','.json','.gz','.csv'):members['research/'+p.name]=p
    for dirname in ('gpu_helpers','native_helpers','semantic_helpers','training_overlay_v5'):
        for p in (HERE/dirname).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:members['research/'+str(p.relative_to(HERE))]=p
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,p in sorted(members.items()):z.writestr(n,p.read_bytes())
    with zipfile.ZipFile(dest) as z:assert z.testzip() is None and len(z.namelist())==len(members)
    retained=debit['parent_training_and_prior_ZIP_raw_debit_bytes']+sum(p.stat().st_size for base in (HERE/'gpu_runs',HERE/'gpu_failures',HERE/'candidate') for p in base.rglob('*') if p.is_file())
    retained +=sum(Path(n).stat().st_size for n in final['paths'])+dest.stat().st_size
    assert retained<=budget['new_components_bytes']['training_all_raw'],'settled training/export allocation exhausted'
    save(HERE/'final_review_manifest.json',dict(status='final_research_review_packaged',at=stamp(),path=str(dest),bytes=dest.stat().st_size,sha256=sha(dest),members=len(members),
          selected=final['selected'],submission_sha256=final['zip_sha256'],charged_component='settled training_all_raw/export headroom',training_export_actual_bytes=retained))
    sync_github()

if __name__=='__main__':finish()
