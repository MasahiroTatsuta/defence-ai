"""両保存版の回収合格後だけ全8戦を集約。stdlibのみ、モデル実行なし。"""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
FIRST=ROOT/'experiments/2026-10-19_reward-probe-kaggle-retry2'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def main():
    previous,current=[read(p/'job01/recovery_report.json') for p in (FIRST,HERE)]
    audits=[read(p/'job01/saved_version_audit.json') for p in (FIRST,HERE)]
    for report,audit,number in zip((previous,current),audits,(2,6)):
        if report['status']!='api_and_all_files_verified' or report['verified_matches']!=number or report['observer_neutral'] is not True or audit['status']!='passed' or audit['kaggle_saved_version_metadata_verified'] is not True:raise ValueError('unverified saved version')
    if read(FIRST/'campaign.json')['probe_files_sha256']!=read(HERE/'campaign.json')['probe_files_sha256']:raise ValueError('probe changed across stages')
    plan=read(HERE/'probe/plan.json');cards=plan['cards']
    runs=[Path(v['run_root'])/'run' for v in (previous,current)]
    out=HERE/'analysis/all8'
    out.mkdir(exist_ok=False)
    metrics=[];pair_reports={cards[0]['block_id']:audits[0],**audits[1]['pairs']}
    if set(pair_reports)!={c['block_id'] for c in cards}:raise ValueError('missing/extra pair')
    for i,card in enumerate(cards):
        match=runs[0 if i<2 else 1]/card['card_id']
        if read(match/'card.json')!=card:raise ValueError('actual card differs')
        m=read(match/'metrics.json');r=read(match/'reward_metrics.json')
        if m['completed'] is not True or m['failure'] or r['completed'] is not True or r['failure']:raise ValueError('incomplete match')
        metrics.append(dict(card_id=card['card_id'],opponent=card['opponent'],color=card['color'],mode=card['mode'],
            action_max_seconds=max(max(v) for v in m['team_action_seconds'].values()),
            conservative_max_seconds=max(max(v) for v in m['conservative_team_seconds'].values()),
            peak_rss_gib=m['peak_rss_bytes']/1024**3,returned_reward_frames=r['frames'],component_receipts=r['component_receipts']))
        if card['mode']=='detail':
            subprocess.run([sys.executable,'-B',str(HERE/'probe/summarize.py'),'--match',str(match),'--out',str(out/card['block_id'])],check=True)
    fields=['block_id','opponent','color','agent','team','model','term','undiscounted_sum','nonzero_receipts']
    with (out/'terms_all_conditions.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for card in cards[1::2]:
            with (out/card['block_id']/'terms.csv').open(newline='') as source:
                for row in csv.DictReader(source):writer.writerow(dict(block_id=card['block_id'],opponent=card['opponent'],color=card['color'],**row))
    max_action=max(v['action_max_seconds'] for v in metrics)
    max_bound=max(v['conservative_max_seconds'] for v in metrics)
    max_rss=max(v['peak_rss_gib'] for v in metrics)
    if max_action>3 or max_bound>3 or max_rss>7.5:raise ValueError('fixed runtime limit failed')
    summary=dict(status='all_eight_diagnostic_matches_verified',verified_matches=8,verified_pairs=4,seed=26110100,
        common_rows=sum(v['exact_stream_rows']['common.jsonl.gz'] for v in pair_reports.values()),
        physical_frames=sum(v['exact_stream_rows']['trace.jsonl.gz'] for v in pair_reports.values()),
        truth_events=sum(v['exact_stream_rows']['truth_events.jsonl.gz'] for v in pair_reports.values()),
        returned_reward_rows=sum(v['returned_reward_rows'] for v in pair_reports.values()),
        component_outputs_checked=sum(v['component_outputs_checked'] for v in pair_reports.values()),
        max_action_seconds=max_action,max_conservative_seconds=max_bound,max_rss_gib=max_rss,metrics=metrics,
        stage_archive_files=previous['raw_files']+current['raw_files'],stage_archive_bytes=previous['output_bytes']+current['output_bytes'],
        stage_inventory_sha256=[v['archive_inventory_sha256'] for v in (previous,current)],
        pair_names=list(pair_reports),tolerance_for_nn_or_behavior=0,performance_samples_added=0,training_runs=0,submission_posts=0,
        local_native_or_model_loads=0,interpretation='同一seed・固定4条件の通常/詳細中立性。強さの比較や全seedへの一般化ではない。',
        terms_csv_sha256=sha(out/'terms_all_conditions.csv'),analysis_source_sha256=sha(__file__))
    save(out/'summary.json',summary)
    print(json.dumps({k:summary[k] for k in ('status','verified_matches','verified_pairs','component_outputs_checked','max_action_seconds','max_conservative_seconds','max_rss_gib')},ensure_ascii=False))

if __name__=='__main__':main()
