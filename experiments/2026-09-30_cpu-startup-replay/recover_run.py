"""defence-ai10保存版2の13戦を再検査し、再現12戦を重複加算せず回収する。"""
import ast
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUN='cpu_startup_replay_20260930T014731Z_5cb2d8'
PREVIOUS=ROOT/'experiments/2026-09-30_cpu-startup-diagnostics'


def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def codes(p):return [''.join(c['source']) for c in read(p)['cells'] if c['cell_type']=='code']


def verify(source):
    raw=source/'files'/RUN;meta=read(source/'kernel-metadata.json')
    assert meta['ref']=='masahirotatsuta/defence-ai10' and meta['currentVersionNumber']==2
    assert not meta['enableGpu'] and not meta['enableInternet']
    notebook=codes(source/'defence-ai10.ipynb')
    assert notebook==codes(ROOT/'kaggle_nb/notebooks/cpu_startup_replay.ipynb')
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(notebook[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','REPLAY_SPEC')}
    base,comp,spec=(values[k] for k in ('SPEC','COMP_SPEC','REPLAY_SPEC'))
    assert comp==read(raw/'comparison_spec.json')
    assert spec==read(raw/'replay_spec.json')==read(HERE/'manifest.json')
    for name,h in comp['helper_sha256'].items():assert sha(raw/'helpers'/name)==h,name
    for name,h in base['base_files'].items():assert sha(raw/'payload'/name)==h,name
    assert sha(raw/base['zip_name'])==base['zip_sha256']
    for m in comp['weight_manifest']['candidates'].values():assert sha(raw/'weights_input'/m['file'])==m['sha256']
    old=PREVIOUS/'recovered'/spec['source_run']
    for name,h in spec['reference_files'].items():
        assert sha(raw/'references'/name)==sha(old/name)==h,name
    assert sha(old/'summary.json')==spec['source_summary_sha256']
    summary=read(raw/'summary.json');analysis=read(raw/'replay_analysis.json')
    assert summary['status']==analysis['status']=='full_replays_complete_pending_recovery'
    assert summary['active_match'] is None and summary['error_matches']==analysis['error_matches']==0
    assert summary['references_verified']==12 and len(summary['matches'])==13 and len(summary['replay_checks'])==12
    assert summary['previous_timeout_completed'] is True and analysis['auto_adopt'] is False
    assert analysis['performance']=='not_evaluable' and analysis['completed_matches']==13
    assert analysis['full_replays_verified']==12 and analysis['previous_timeout_completed'] is True
    assert summary['environment']==read(raw/'environment.json')==read(old/'environment.json')
    sys.path.insert(0,str(raw/'helpers'))
    from check_result import check_result
    from check_outputs import check_outputs,check_pair
    from full_replay_check import check_full_replay
    first_actions=[];all_own_times=[];all_team_times=[];replay_frames=0;proofs=[]
    expected_names=[]
    for card,row in zip(spec['schedule'],summary['matches']):
        name=card['name'];expected_names.append(name);dest=raw/'matches'/name;original=raw/'references/matches'/name
        assert row['directory']=='matches/'+name
        assert all(row[k]==card[k] for k in ('kind','seed','candidate','color','opponent'))
        checked=dict(check_result(dest,card['color']),**check_outputs(dest,row))
        assert all(row[k]==v for k,v in checked.items()),name
        metrics=read(dest/'metrics.json')
        assert metrics['cold_model_verified'] is True and metrics['includes_first_model_load'] is True
        assert metrics['action_failures']==[] and 0<len(metrics['cpu_affinity'])<=4
        times=metrics['team_action_seconds'][card['color']]
        first_actions.append(times[0]);all_own_times.extend(times)
        all_team_times.extend(t for v in metrics['team_action_seconds'].values() for t in v)
        expected=dict(base['agent_files'],**{'__init__.py':spec['agent_sha256']['eager_dependency'],
            'model.pth':comp['weight_manifest']['candidates'][card['candidate']]['sha256'],
            'checkpoint.json':hashlib.sha256(comp['checkpoint_text'][card['candidate']].encode()).hexdigest()})
        assert read(dest/'agent_manifest.json')==expected
        assert row['weight_sha256']==expected['model.pth'] and sha(dest/'active_checkpoint.json')==expected['checkpoint.json']
        assert check_pair(original,dest)
        if card['kind']=='replay':
            oldrow=check_result(original,card['color']);oldrow.update(variant='A',seed=card['seed'])
            check_outputs(original,oldrow)
            proof=check_full_replay(original,dest)
            assert proof==read(dest/'replay_check.json')
            proofs.append(dict(name=name,**proof));replay_frames+=row['trace']['frames']
        else:
            assert name=='evaluation_BenchMark_26092915_Blue_L50'
            oldmetrics=read(original/'metrics.json')
            assert len(oldmetrics['action_failures'])==1 and oldmetrics['action_failures'][0]['timeout']
            assert read(original/'0/validation_results.json')['status']=='error'
            assert read(original/'trace_manifest.json')['completed'] is False
        print('検査済み:',len(expected_names),'/ 13',name,flush=True)
    assert proofs==summary['replay_checks']
    assert sorted(expected_names)==sorted(p.name for p in (raw/'matches').iterdir() if p.is_dir())
    assert max(all_team_times)<3.0
    for name,h in expected.items():assert sha(raw/'payload/eval/SubmissionAgent'/name)==h,name
    old_summary=read(old/'summary.json');old_names={Path(r['directory']).name for r in old_summary['matches']}
    assert len(old_names)==81 and set(expected_names[:12])<=old_names and expected_names[-1] not in old_names
    original_schedule=read(old/'comparison_spec.json')['schedule']
    scheduled_names={f'{phase}_{opponent}_{seed}_{color}_{candidate}' for phase,seed,color,opponent,candidate in original_schedule}
    completed_unique=old_names|set(expected_names)
    assert len(scheduled_names)==132 and len(completed_unique)==82 and completed_unique<=scheduled_names
    last=summary['matches'][-1]
    return dict(status='full_replays_verified',kernel=meta['ref'],version=2,run_id=RUN,
        elapsed_seconds=summary['elapsed_seconds'],completed_matches=13,replays_verified=12,
        replay_frames_verified=replay_frames,new_unique_matches=1,errors=0,
        action_calls_verified=len(all_own_times),max_own_action_seconds=max(all_own_times),
        max_either_team_action_seconds=max(all_team_times),max_first_action_seconds=max(first_actions),
        peak_rss_bytes=max(r['peak_rss_bytes'] for r in summary['matches']),
        previous_timeout_match=dict(name=expected_names[-1],outcome=last['outcome'],score=last['score'],
            max_action_seconds=last['max_team_action_seconds'],action_calls=last['action_calls'],
            elapsed_seconds=last['elapsed_seconds'],end_reason=last['end_reason']),
        old_comparison_matches=81,unique_completed_cards_across_runs=82,unexecuted_cards=50,
        remaining_card_names=sorted(scheduled_names-completed_unique),
        original_comparison_summary_unchanged=True,auto_adopt=False,performance='not_evaluable',
        next_step='Prepare provenance-preserving resumption of 50 unexecuted cards; keep 12 replays separate',
        limits='Exact trajectories confirmed only for these 12 cards; prior invalid match retained; no automatic score aggregation or submission replacement.')


def main(source):
    report=verify(source);raw=source/'files'/RUN
    destroot=HERE/'recovered'/RUN;binary=ROOT/'checkpoints/2026-09-30_cpu-startup-replay'/RUN
    inventory={};files=read(source/'inventory.json');assert len(files)==492
    for filename,item in files.items():
        p=source/'files'/filename;rel=p.relative_to(raw)
        assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes']
        dest=(binary if p.suffix in ('.zip','.pth','.pyc') else destroot)/rel
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
        inventory[str(rel)]=dict(**item,stored=str(dest.relative_to(ROOT)))
    for name in ('defence-ai10.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json'):
        p=destroot/name;shutil.copyfile(source/name,p)
        inventory['@api/'+name]=dict(bytes=p.stat().st_size,sha256=sha(p),stored=str(p.relative_to(ROOT)))
    report.update(output_files=492,output_bytes=sum(v['bytes'] for v in files.values()),api_artifacts=4)
    (HERE/'recovery_inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n')
    (HERE/'recovery_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='remaining_card_names'},ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
