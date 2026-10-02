"""Verify an incomplete recovery without promoting it to a completed part."""
import hashlib
import json
from pathlib import Path
import sys
import zlib

from fresh_analysis import KEY, expected_agent, validate_plan
from verify_results import FROZEN

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RECOVERED=HERE/'part1_recovered'


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def codes(nb):
    return [hashlib.sha256((''.join(c['source']) if isinstance(c['source'],list) else c['source']).encode()).hexdigest()
        for c in nb['cells'] if c['cell_type']=='code']


def partial_gzip(path):
    # Missing gzip trailers are evidence of termination, never completed streams.
    decoder=zlib.decompressobj(16+zlib.MAX_WBITS)
    raw=decoder.decompress(path.read_bytes())
    lines=raw.splitlines(keepends=True)
    rows=[]
    for line in lines:
        if line.endswith(b'\n'):rows.append(json.loads(line))
    return rows,dict(gzip_complete=decoder.eof,complete_json_lines=len(rows),
        recovered_uncompressed_bytes=len(raw),trailing_partial_line=bool(lines and not lines[-1].endswith(b'\n')))


def main():
    spec=read(HERE/'manifest.json');validate_plan(spec)
    meta=read(RECOVERED/'kernel-metadata.json')
    assert meta['id']==136755213 and meta['currentVersionNumber']==1
    assert meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['kernelDataSources']==['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
    assert codes(read(RECOVERED/'defence-ai15.ipynb'))==codes(read(ROOT/'kaggle_nb/notebooks/cpu_tf1_fresh_part1.ipynb'))
    index=read(HERE/'part1_recovery_checks/output-index.json')
    names=[r.get('fileName') or r['fileNameNullable'] for r in index]
    selected=[n for n in names if n.startswith('cpu_tf1_fresh_p1_') and '/__pycache__/' not in n]
    assert len(selected)==len(set(selected))==335 and len({n.split('/')[0] for n in selected})==1
    run=RECOVERED/'files'/selected[0].split('/')[0]
    for n in selected:assert (RECOVERED/'files'/n).is_file(),n
    state=read(run/'summary.json')
    assert state['run_id']==run.name and state['part']==1 and state['plan_id']==spec['plan_id']
    assert state['status']=='failed' and state['error_matches']==1 and state['planned_matches']==40
    assert state['comparison']==read(run/'comparison_spec.json')==spec
    assert state['failure_stage']=='evaluating' and state['reason']=='時間制限: match.log'
    rows=state['matches'];schedule=spec['parts'][0]['schedule']
    assert len(rows)==12 and [tuple(r[k] for k in KEY) for r in rows]==[tuple(c[k] for k in KEY) for c in schedule[:12]]
    for n,h in spec['helper_sha256'].items():assert sha(FROZEN/n)==sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for item in spec['weight_manifest']['candidates'].values():
        path=run/'weights_input'/item['file']
        assert sha(path)==item['sha256'] and path.stat().st_size==item['bytes']
    assert read(run/'environment.json')==state['environment']==read(FROZEN.parent/'environment.json')
    sys.path.append(str(FROZEN))
    from fallback_verify import check_match, pair_check
    from check_result import check_result
    for i,row in enumerate(rows):
        dest=run/row['directory']
        assert row['candidate']=='L50' and row['weight_sha256']==spec['fixed_weight_sha256']
        assert row['directory']==f"matches/{i:02d}_{row['seed']}_{row['color']}_{row['opponent']}_{row['variant']}"
        assert read(dest/'agent_manifest.json')==expected_agent(spec)
        assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
        checked=dict(check_result(dest,row['color']),**check_match(dest,row,None))
        assert all(row[k]==v for k,v in checked.items()),row['directory']
        assert {str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()}==row['files_sha256']
    pairs=[]
    for a,b in zip(rows[::2],rows[1::2]):
        paths={r['variant']:run/r['directory'] for r in (a,b)}
        pairs.append(dict(seed=a['seed'],color=a['color'],opponent=a['opponent'],**pair_check(paths['A'],paths['TF1'])))
    assert pairs==state['pair_checks']
    failed=run/'matches'/state['active_match']
    card=schedule[12]
    assert state['active_match']==f"12_{card['seed']}_{card['color']}_{card['opponent']}_{card['variant']}"
    assert read(failed/'agent_manifest.json')==expected_agent(spec)
    for n,h in expected_agent(spec).items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
    traces,trace_partial=partial_gzip(failed/'trace.jsonl.gz')
    decisions,decision_partial=partial_gzip(failed/'decisions.jsonl.gz')
    fallbacks,fallback_partial=partial_gzip(failed/'fallback.jsonl.gz')
    pipeline,pipeline_partial=partial_gzip(failed/'weapon_pipeline.jsonl.gz')
    assert traces and decisions and fallbacks and pipeline
    missing=[n for n in ('0/validation_results.json','metrics.json','trace_manifest.json','decision_manifest.json','fallback_manifest.json') if not (failed/n).exists()]
    assert '0/validation_results.json' in missing and 'metrics.json' in missing
    inventory={n:dict(bytes=(RECOVERED/'files'/n).stat().st_size,sha256=sha(RECOVERED/'files'/n)) for n in selected}
    for n in ('defence-ai15.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt'):
        f=RECOVERED/n;inventory[n]=dict(bytes=f.stat().st_size,sha256=sha(f))
    (HERE/'part1_recovery_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
    report=dict(status='failed_incomplete_recovered',part_integrity='incomplete_failed',plan_id=spec['plan_id'],
        run_id=run.name,saved_version_verified=1,saved_settings_verified=True,saved_code_cells_verified=True,
        planned_matches=40,completed_matches_verified=12,completed_pairs_verified=6,error_matches=1,
        failed_card=card,not_started_matches=27,outstanding_matches=28,elapsed_seconds=state['elapsed_seconds'],
        failure_stage=state['failure_stage'],reason=state['reason'],output_files_verified=335,api_files_verified=4,
        recovered_bytes=sum(r['bytes'] for r in inventory.values()),primary='not_evaluable',auto_adopt=False,
        verified_parts=[],selection_candidates=[],next_part_allowed=False,
        max_completed_conservative_action_seconds=max(r['fallback']['max_conservative_action_seconds'] for r in rows),
        peak_completed_rss_gib=max(r['peak_rss_bytes'] for r in rows)/1024**3,
        failed_partial=dict(trace=trace_partial,decisions=decision_partial,fallback=fallback_partial,pipeline=pipeline_partial,
            last_trace_index=traces[-1]['index'],last_trace_simulation_seconds=traces[-1]['state']['time'],
            last_decision_simulation_seconds=decisions[-1]['time'],last_fallback_simulation_seconds=fallbacks[-1]['time'],
            last_pipeline_simulation_seconds=pipeline[-1]['time'],missing_final_files=missing,
            match_log_tail=(failed/'match.log').read_text()[-3000:]))
    (HERE/'part1_failure_verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
