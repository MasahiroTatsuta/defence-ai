#!/usr/bin/env python3
"""現在の引き継ぎを読取り照合。stdlibのみ。ネットワーク/ML/POST/書込みなし。"""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/'experiments/2026-11-12_next-strategy-budget'
PERF = ROOT/'experiments/2026-11-12_half-performance'
NATIVE = ROOT/'experiments/2026-11-12_residual-half'
D0 = ROOT/'experiments/2026-11-13_mission-trace-diagnostic'
D1 = ROOT/'experiments/2026-11-13_d1-native-probe'
G1 = ROOT/'experiments/2026-11-13_mission-switch-design'
G1SOURCE = ROOT/'experiments/2026-11-13_g1-source'
G1NATIVE = ROOT/'experiments/2026-11-13_g1-native-resource'
LATEST_PATCH = ROOT/'experiments/2026-11-13_public-latest-patch'
G1DEADLINE = ROOT/'experiments/2026-11-13_g1-deadline-performance'
ARTIFACTS = {
    'submissions/learnerr0_v120_20261112_ready.zip': '62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13',
    'experiments/2026-11-12_residual-half/candidate/SwitchResidual_half_candidate.zip': '1e270116590d25fa20af032bf5a17843d2c0d382947a0bb067382a3dbe2867ff',
    'experiments/2026-11-12_half-performance/artifacts/half_residual_20261112_final_review.zip': '9c3c9356b014655126758defd482bca80e18a8457fa9d382b1e4fe4be6ea3bed',
    'experiments/2026-11-06_v120-native-source/v120_native_source.zip': '2b3278da759ffcf47918ff19b2ced589b446e33d5fa7789408df89c457cd69f2',
    'zip_data/simulator_dist_v1.2.0.zip': '5dbb73bb23f0e54cb33da6b42d5986ce13f72b64c60dc913581b1e9b18fff4bc',
}


def read(path): return json.loads(path.read_bytes())
def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''): h.update(block)
    return h.hexdigest()


def inspect(verify_local=False):
    now = datetime.now(timezone.utc)
    result = dict(checked_utc=now.isoformat(), read_only=True, network_used=False,
                  ML_imported=any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))
    issues = []
    try:
        for name, pin in read(PLAN/'handoff_receipt_pins.json').items():
            if sha(ROOT/name) != pin: issues.append('固定完了票SHA不一致: '+name)
        done=read(PERF/'completion.json'); artifact=read(PERF/'final_artifact.json')
        review=read(PERF/'delivery_manifest.json'); native=read(NATIVE/'independent_check.json')
        supplement=read(PERF/'supplemental_independent_check.json')
        if done['status'] != 'all_pipeline_outputs_recovered_verified_and_exported' or done['selected'] != 'R0': issues.append('最終選択/全工程完了状態が想定と異なる')
        if sha(PERF/'final_artifact.json') != done['artifact_sha256']: issues.append('自動成果物票SHA不一致')
        if sha(PERF/'completion.json') != review['original_pipeline_completion_sha256']: issues.append('最終レビューから完了票へのSHA不一致')
        if native['native_matches'] != 12 or supplement['cases'] != 199 or supplement['raw_files'] != 3206: issues.append('native/全試合数が想定と異なる')
        if artifact['counts'] != dict(resource=20,exploration=160,selected_ZIP=7): issues.append('完了工程の試合数不一致')
        if read(PERF/'exploration_gate.json')['passed'] is not False: issues.append('半減候補の不採用gate不一致')
        if list((PERF/'comparison_runs').glob('confirmation_*')): issues.append('未開始のはずの追試attemptが存在')
        plan=read(PLAN/'next_budget.json'); n1=plan['N1_single_residual_2h']; active=read(PLAN/'analysis_budget.json')
        deadline=datetime.fromisoformat(plan['deadline_utc']); remaining=(deadline-now).total_seconds()
        result.update(selection='R0',resource_matches=20,exploration_matches=160,native_matches=12,
            total_new_matches=199,raw_files=3206,confirmation360_started=False,actual_v120_ZIP7_completed=True,
            overall_deadline_utc=deadline.isoformat(),overall_clock_expired=now>=deadline,
            GPU_spent_seconds=plan['GPU_used_seconds'],GPU_remaining_seconds=plan['GPU_remaining_seconds'],GPU_cap_seconds=79200,
            current_reserved_bytes=active['global_reserved_bytes'],retention_cap_bytes=active['cap_bytes'],
            N1_launch_ready=n1['launch_ready'],N1_proposed_GPU_upper_seconds=n1['GPU_upper_seconds'],
            N1_deadline_fits_now=Decimal(str(remaining))>=Decimal(n1['total_wall_seconds']),
            D0_deadline_fits_now=remaining>=plan['recommended_immediate_diagnostic']['total_wall_seconds'],
            next_work='D0: 保存済み軌跡の任務失敗・欠測診断。N1はGPU上限/期限と新Source/seed等の条件未達',
            strategy_list='docs/STRATEGY_BACKLOG.md',quota_observed_at=read(PLAN/'quota_observation.json')['at'])
        if plan['execution_released'] or n1['launch_ready']: issues.append('この設計票は実行解放用ではない')
        diagnostic=read(D0/'completion.json'); diag_delivery=read(D0/'artifact_manifest.json')
        if sha(D0/'artifact_manifest.json')!=diagnostic['artifact_manifest_sha256']: issues.append('D0成果物票SHA不一致')
        for name,pin in diagnostic['verification_receipt_pins'].items():
            if sha(D0/name)!=pin: issues.append('D0検査完了票SHA不一致: '+name)
        if diagnostic['status']!='saved_trace_diagnostic_completed_and_exported': issues.append('D0未完了')
        if diagnostic['cases']!=160 or diagnostic['calls']!=274202 or diagnostic['new_GPU_seconds']!=0 or diagnostic['new_matches']!=0:
            issues.append('D0全量/新実行数不一致')
        allocation=read(D0/'retention_supplement.json')
        if allocation['global_reserved_bytes']>allocation['cap_bytes']: issues.append('D0保持予約超過')
        result.update(D0_status=diagnostic['status'],D0_cases=160,D0_calls=274202,D0_team_frames=83332,
            D0_native_shared_sensor_probe_executed=False,D0_diagnostic_only=True,
            current_reserved_bytes=allocation['global_reserved_bytes'],D0_actual_retained_bytes=diagnostic['retention']['actual_phase_bytes'],
            D0_report='experiments/2026-11-13_mission-trace-diagnostic/result.md',
            next_work='D1: 護衛MWS共有入口と射撃ゲートのnative計測仕様をSource/新seed/全予算へ接続。D0は完了、N1は未解放')
        result.pop('D0_deadline_fits_now',None)
        if verify_local:
            archive=ROOT/diag_delivery['path']
            if not archive.is_file() or sha(archive)!=diag_delivery['sha256']: issues.append('D0レビューZIP不足/SHA不一致')
            for name,pin in diagnostic['derived_file_pins'].items():
                if not (D0/name).is_file() or sha(D0/name)!=pin: issues.append('D0派生表/HTML SHA不一致: '+name)
        if (D1/'budget.json').exists():
            b=read(D1/'budget.json');native=read(D1/'native_completion.json') if (D1/'native_completion.json').exists() else None
            source=read(D1/'source_completion.json') if (D1/'source_completion.json').exists() else None
            result.update(current_reserved_bytes=b['total_reserved_bytes'],D1_status=native['status'] if native else 'native validation in progress; completion receipt required',
                D1_Source=source['kernel_ref'] if source else 'publication not verified',D1_new_GPU_seconds=0,D1_planned_matches=8,
                D1_native_all_recovered=bool(native),D1_phase_deadline_utc=b['stage_deadline_utc'],
                next_work='D1 scriptの全回収・検査を完了し、合法共有入口と射撃ゲートのnative原票から次案を決める')
            if b['total_reserved_bytes']>b['cap_bytes']:issues.append('D1保持予約超過')
            if (D1/'completion.json').exists():
                complete=read(D1/'completion.json')
                if sha(D1/'diagnosis.json')!=complete['diagnosis_sha256']:issues.append('D1診断SHA不一致')
                result['D1_status']=complete['status']
                result['next_work']='D1完了。護衛MWSに依存しない任務切替を、届く味方位置/速度/敵航跡で設計し、CPU比較を予算化する'
        if (G1/'full_pipeline_budget.json').exists():
            g=read(G1/'full_pipeline_budget.json');p=read(G1/'pilot_budget.json');a=read(G1/'analysis_budget.json')
            result.update(current_reserved_bytes=a['global_reserved_bytes'],G1_design_status='reference_and_budget_only_not_deployed',
                G1_full_hours=g['total_wall_hours'],G1_pilot_hours=p['total_wall_hours'],G1_full_launch_ready=g['launch_ready'],
                G1_full_deadline_fit_now=(deadline-now).total_seconds()>=g['total_wall_seconds'],
                G1_pilot_deadline_fit_now=(deadline-now).total_seconds()>=p['total_wall_seconds'],
                G1_retention_proposal_active=g['settlement_activated'],G1_numeric_seeds_reserved=False,
                next_work='G1参照設計をAgentへ実装し、Source固定・新seed全監査・前半native/資源を接続。全67h工程は元期限に入らず未解放')
            if g['launch_ready'] or g['settlement_activated']:issues.append('G1は未解放設計のはず')
        if (G1SOURCE/'budget.json').exists():
            budget=read(G1SOURCE/'budget.json');binding=read(G1SOURCE/'seed_binding.json')
            result.update(current_reserved_bytes=budget['global_reserved_bytes'],G1_numeric_seeds_reserved=True,
                G1_seed_count=sum(len(v) for v in binding['reserved_ranges'].values()),
                G1_pilot_stage_deadline_utc=budget['stage_deadline_utc'],G1_native_released=False,
                G1_resource_released=False,G1_performance_released=False,
                G1_Source_status='CPU contract/recovery in progress; completion receipt required')
            if budget['global_reserved_bytes']>budget['retention_cap_bytes']:issues.append('G1前半保持予約超過')
            if (G1SOURCE/'completion.json').exists():
                completed=read(G1SOURCE/'completion.json');artifact=read(G1SOURCE/'artifact_manifest.json')
                if completed['status']!='G1_Agent_Source_CPU_contract_seed_audit_completed_and_exported':issues.append('G1 Source完了状態不一致')
                for name,pin in completed['verification_receipt_pins'].items():
                    if sha(G1SOURCE/name)!=pin:issues.append('G1 Source検査票SHA不一致: '+name)
                if sha(G1SOURCE/'artifact_manifest.json')!=completed['artifact_manifest_SHA256']:issues.append('G1 Source成果物票SHA不一致')
                if verify_local:
                    if sha(ROOT/artifact['path'])!=artifact['sha256']:issues.append('G1 SourceレビューZIP SHA不一致')
                    if sha(G1SOURCE/'G1_candidate.zip')!=completed['candidate_SHA256']:issues.append('G1候補ZIP SHA不一致')
                    if sha(G1SOURCE/'g1_source.zip')!=completed['source_SHA256']:issues.append('G1 Source ZIP SHA不一致')
                result.update(G1_design_status='Agent_implemented_CPU_contract_qualified_live_native_pending',
                    G1_Source_status=completed['status'],G1_Source=completed['source'],G1_Source_POST=completed['Source_POST'],
                    G1_failed_Source_POST=completed['failed_Source_POST'],G1_live_native_matches=0,G1_performance_samples_added=0,
                    G1_Source_retries_remaining=0,G1_native_retry_reserved=1,
                    next_work='G1 native12→資源20の計測/回収gateを接続。残時計/予算とlive Input/枠を再確認してから解放。性能67hは未解放')
                result.pop('G1_pilot_deadline_fit_now',None)
                result['G1_remaining_pilot_requires_reforecast']=True
        if (G1NATIVE/'budget.json').exists():
            native_budget=read(G1NATIVE/'budget.json')
            result.update(current_reserved_bytes=native_budget['global_reserved_bytes'],G1_native_resource_status='execution_or_final_audit_in_progress',
                G1_native_resource_report='experiments/2026-11-13_g1-native-resource/result.md')
            if (G1NATIVE/'completion.json').exists():
                c=read(G1NATIVE/'completion.json');artifact=read(G1NATIVE/'artifact_manifest.json');check=read(G1NATIVE/'independent_check.json')
                if c['status']!='G1_native12_resource20_completed_verified_exported':issues.append('G1 native/資源の完了状態不一致')
                for n,pin in c['verification_receipt_pins'].items():
                    if sha(G1NATIVE/n)!=pin:issues.append('G1 native/資源の完了票SHA不一致: '+n)
                if sha(G1NATIVE/'artifact_manifest.json')!=c['artifact_manifest_SHA256']:issues.append('G1 native/資源の成果物票SHA不一致')
                if c['native_matches']!=12 or c['resource_matches']!=20 or c['errors_in_accepted32']!=0:issues.append('G1 native/資源の件数不一致')
                if verify_local and sha(ROOT/artifact['path'])!=artifact['sha256']:issues.append('G1 nativeレビューZIP SHA不一致')
                result.update(current_reserved_bytes=c['global_reserved_bytes'],G1_native_resource_status=c['status'],
                    G1_design_status='Agent_Source_native_resource_qualified_performance_pending',
                    G1_remaining_pilot_requires_reforecast=False,
                    G1_live_native_matches=12,G1_resource_matches=20,G1_accepted_match_errors=0,G1_support=c['support'],
                    G1_new_GPU_seconds=0,G1_new_performance_samples=0,G1_Source_Agent_bytes_unchanged=True,
                    G1_current_primary_matches=32,G1_actual_completed_matches=check['physical_completed_matches'],
                    G1_CPU_retry_jobs_used=1,G1_complete_controllers_must_not_restart=True,
                    next_work='実測資源でG1性能比較の全予算を再設計。全67hは元期限に入らず、性能/採用は未解放。既存R0を維持')
        if (LATEST_PATCH/'completion.json').exists():
            p=read(LATEST_PATCH/'completion.json');summary=read(LATEST_PATCH/'summary.json')
            result.update(current_reserved_bytes=max(result['current_reserved_bytes'],p['global_reserved_bytes']),
                latest_public_patch_name=summary['name'],latest_public_rating=summary['public_rating'],latest_public_details=summary['detail_record'],
                public_patch_not_controlled_samples=True)
            if verify_local and sha(ROOT/p['artifact'])!=p['artifact_SHA256']:issues.append('最新公開パッチZIP SHA不一致')
        if (G1DEADLINE/'full_pipeline_budget.json').exists():
            b=read(G1DEADLINE/'full_pipeline_budget.json');a=read(G1DEADLINE/'analysis_budget.json')
            if a['global_reserved_bytes']!=result['current_reserved_bytes']+a['additional_bytes']:issues.append('G1期限内設計の現在保持台帳不一致')
            if b['proposed_global_reserved_bytes']!=a['global_reserved_bytes']+b['proposed_new_bytes']:issues.append('G1期限内設計の提案保持計算不一致')
            if b['proposed_global_reserved_bytes']>b['cap_bytes']:issues.append('G1期限内設計の提案保持超過')
            if b['launch_ready'] or b['performance_allocation_activated'] or b['G1_adoption_released']:issues.append('G1期限内設計を実行解放と誤認')
            if b['CPU_retry_jobs_remaining']!=0 or b['Source_retry_jobs_remaining']!=0:issues.append('G1既消費retryを復活させない')
            result.update(current_reserved_bytes=a['global_reserved_bytes'],
                G1_deadline_design='exploration160_and_unchanged_R0_export_17h_not_launched',
                G1_deadline_design_hours=17,G1_deadline_design_fits_now=(deadline-now).total_seconds()>=b['total_wall_seconds'],
                G1_latest_workflow_start_utc=b['latest_workflow_start_utc'],G1_proposed_global_bytes=b['proposed_global_reserved_bytes'],
                G1_performance_budget_activated=False,G1_performance_released=False,G1_adoption_released=False,
                G1_native_retry_reserved=0,G1_CPU_retry_jobs_remaining=0,
                next_work='元期限内17h票の残時計を確認し、新しい探索160 Notebook/統計/回収/最小監視を凍結接続。独立360とG1採用は未解放、R0維持')
            if (G1DEADLINE/'completion.json').exists():
                c=read(G1DEADLINE/'completion.json')
                if c['status']!='deadline_performance_design_verified_exported_no_execution':issues.append('G1期限内設計の完了状態不一致')
                for name,pin in c['verification_receipt_pins'].items():
                    if sha(G1DEADLINE/name)!=pin:issues.append('G1期限内設計票SHA不一致: '+name)
                if verify_local and sha(ROOT/c['artifact_path'])!=c['artifact_SHA256']:issues.append('G1期限内設計ZIP SHA不一致')
    except (OSError,KeyError,ValueError,TypeError) as exc:
        issues.append('完了票/設計票の不足または不正: '+type(exc).__name__)
    result['local_artifacts']=[]
    for name,pin in ARTIFACTS.items():
        p=ROOT/name;entry=dict(path=name,exists=p.is_file())
        if p.is_file():
            entry['bytes']=p.stat().st_size
            if verify_local:
                entry['SHA_verified']=sha(p)==pin
                if not entry['SHA_verified']: issues.append('ローカル成果物SHA不一致: '+name)
        elif verify_local: issues.append('ローカル専用成果物不足: '+name)
        result['local_artifacts'].append(entry)
    try:
        state=read(ROOT/'experiments/2026-11-02_pmix-live-backend/detached_monitor_state.json')
        result['legacy_CPU_watch']={k:state.get(k) for k in ('status','last_poll_utc','scope')}
    except (OSError,ValueError): result['legacy_CPU_watch']={'status':'local_state_missing; terminal not assumed'}
    try:
        ps=subprocess.run(['ps','-ax','-o','pid=,args='],capture_output=True,text=True,timeout=10,check=True)
        result['legacy_watch_PIDs']=[line.split()[0] for line in ps.stdout.splitlines() if 'python' in line and 'watch_detached_cpu.py' in line]
    except (OSError,subprocess.SubprocessError): result['legacy_watch_PIDs']='unverified'
    result['issues']=issues;result['status']='passed' if not issues else 'needs_attention'
    result['verification_scope']='immutable completion receipts, G1 deadline-design receipts, optional selected ZIPs and D0 derived tables; not all raw-files or new native compatibility; no live quota call'
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify-local',action='store_true',help='主要5ローカル成果物のSHAも照合。不足時exit2。')
    a=p.parse_args();r=inspect(a.verify_local);print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0 if r['status']=='passed' else 2


if __name__=='__main__': raise SystemExit(main())
