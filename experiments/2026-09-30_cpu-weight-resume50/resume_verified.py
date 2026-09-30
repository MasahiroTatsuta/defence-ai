"""旧81件＋新規1件を出所付きで引継ぎ。再現12件と過去の失敗を分離保存。"""
import copy
import hashlib
import json
from pathlib import Path
import shutil
from artifacts import find_inputs,sha
from check_result import check_result
from check_outputs import check_outputs,check_pair
from full_replay_check import check_full_replay
from trace_io import save


def read(p):return json.loads(Path(p).read_text())


def locate(root,source):
    candidates=[p.parent for p in find_inputs(root,'summary.json')
        if p.parent.name==source['run_id'] and sha(p)==source['files']['summary.json']]
    assert len(candidates)==1, '必要な保存版Outputが一意に見つかりません: '+source['kernel']
    path=candidates[0]
    for name,h in source['files'].items():assert sha(path/name)==h,('入力SHA不一致',name)
    return path


def provenance(directory,origin_key,container_run,origin,carried):
    manifest=read(Path(directory)/'agent_manifest.json')
    return dict(origin_key=origin_key,origin_run=origin['run_id'],origin_kernel=origin['kernel'],
        origin_version=origin['version'],container_run=container_run,carried=carried,
        agent_init_sha256=manifest['__init__.py'],agent_manifest_sha256=sha(Path(directory)/'agent_manifest.json'))


def verified_row(path,row,spec,base,mode):
    checked=dict(check_result(path,row['color']),**check_outputs(path,row))
    assert all(row[k]==v for k,v in checked.items()), '原本と集計が不一致'
    files=read(Path(path)/'agent_manifest.json')
    expected=dict(base['agent_files'],**{'__init__.py':spec['agent_sha256'][mode],
        'model.pth':spec['weight_manifest']['candidates'][row['candidate']]['sha256'],
        'checkpoint.json':hashlib.sha256(spec['checkpoint_text'][row['candidate']].encode()).hexdigest()})
    assert files==expected and row['weight_sha256']==expected['model.pth']
    if mode=='eager_dependency':assert read(Path(path)/'metrics.json')['cold_model_verified'] is True


def restore(root,out,state,spec,base):
    out=Path(out);old=locate(root,spec['sources']['old']);replay=locate(root,spec['sources']['replay'])
    previous=read(old/'summary.json');new=read(replay/'summary.json');old_spec=read(old/'comparison_spec.json')
    for k in ('schedule','candidates','colors','opponents','seeds','smoke_seeds','weight_manifest','checkpoint_text'):
        assert old_spec[k]==spec[k],('比較条件が変化',k)
    assert previous['status']=='failed' and len(previous['matches'])==81 and previous['error_matches']==1
    assert previous['matches'][:33]==read(old/'resume_source_summary.json')['matches']
    assert new['status']=='full_replays_complete_pending_recovery' and len(new['matches'])==13 and new['error_matches']==0
    assert new['previous_timeout_completed'] and len(new['replay_checks'])==12
    rows=copy.deepcopy(previous['matches']);origins=copy.deepcopy(spec['origins'])
    origins['current'].update(run_id=out.name)
    for i,row in enumerate(rows):
        assert [row[k] for k in ('phase','seed','color','opponent','candidate')]==spec['schedule'][i]
        directory=old/row['directory'];verified_row(directory,row,spec,base,'original')
        key='original33' if i<33 else 'original48'
        row['provenance']=provenance(directory,key,old.name,origins[key],True)
        if (i+1)%10==0:print('引継ぎ検査:',i+1,'/ 82',flush=True)
    proofs=[]
    for row in new['matches'][:12]:
        assert row['kind']=='replay' and row['seed']==26092914
        directory=replay/row['directory'];verified_row(directory,row,spec,base,'eager_dependency')
        proof=check_full_replay(old/row['directory'],directory)
        assert proof==read(directory/'replay_check.json')
        proofs.append(dict(name=Path(row['directory']).name,**proof))
    assert proofs==new['replay_checks']
    row=copy.deepcopy(new['matches'][-1]);row['phase']='evaluation'
    assert row['kind']=='previous_timeout'
    assert [row[k] for k in ('phase','seed','color','opponent','candidate')]==spec['schedule'][81]
    directory=replay/row['directory'];verified_row(directory,row,spec,base,'eager_dependency')
    assert check_pair(old/row['directory'],directory)
    assert read(old/row['directory']/'metrics.json')['action_failures'][0]['timeout'] is True
    assert read(old/row['directory']/'0/validation_results.json')['status']=='error'
    row['provenance']=provenance(directory,'replay_new1',replay.name,origins['replay_new1'],True);rows.append(row)
    assert len({r['directory'] for r in rows})==82
    pairs=[]
    for i in range(0,81,3):
        group=rows[i:i+3];paths={r['candidate']:old/r['directory'] for r in group}
        assert set(paths)==set(spec['candidates'])
        for other in ('A26','B42'):assert check_pair(paths['L50'],paths[other])
        pairs.append(dict(**{k:group[0][k] for k in ('phase','seed','color','opponent')},matched=True,candidates=spec['candidates']))
    assert pairs==previous['paired_checks']
    # 全検査後にコピー。旧失敗を成功ログで上書きせず別パスへ残す。
    for i,row in enumerate(rows):
        source=old if i<81 else replay;dest=out/row['directory'];dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(source/row['directory'],dest)
    for row in new['matches'][:12]:
        dest=out/'replay_evidence'/Path(row['directory']).name;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(replay/row['directory'],dest)
    for label,source in (('action_timeout',old/new['matches'][-1]['directory']),('missile_logging',old/'previous_failed_match')):
        dest=out/'previous_failures'/label;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(source,dest)
    for key,source in (('old',old),('replay',replay)):
        dest=out/'source_records'/key;dest.mkdir(parents=True)
        for name in ('summary.json','comparison_spec.json'):shutil.copyfile(source/name,dest/name)
    save(out/'source_records/original33_summary.json',read(old/'resume_source_summary.json'))
    save(out/'source_records/original33_spec.json',read(old/'resume_source_spec.json'))
    save(out/'origins.json',origins)
    proof=dict(status='passed',inherited_matches=82,original_matches=81,recovered_new_match=1,
        replay_checks=proofs,excluded_replays=12,previous_failures_preserved=['action_timeout','missile_logging'],
        source_runs={k:v['run_id'] for k,v in spec['sources'].items()},
        note='import位置変更前81件＋変更後1件。12カードで全経路一致、全条件での同値性は未証明。')
    save(out/'resume_check.json',proof)
    state.update(matches=rows,paired_checks=pairs,inherited_matches=82,error_matches=0,
        origins=origins,resume_verified=True,excluded_replays=12,previous_failures_preserved=proof['previous_failures_preserved'])
    return proof
