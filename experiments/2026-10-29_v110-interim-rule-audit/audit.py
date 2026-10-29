"""実提出ZIP/凍結Sourceをstdlibで静的点検。運営の適合認定ではない。"""
import ast,hashlib,json,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
SUBMIT=ROOT/'submissions/learnerr0_e30_20261029_ready.zip'
SOURCE=ROOT/'experiments/2026-10-29_o1-raw-main/bundles/o1_raw_learning_sources.zip'

def digest(data):return hashlib.sha256(data).hexdigest()
def calls(tree):
    return [dict(line=n.lineno,call=ast.unparse(n.func)) for n in ast.walk(tree)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
        and isinstance(n.func.value,ast.Attribute) and n.func.value.attr=='manager']
def main():
    report=dict(status='static_review_completed_not_organizer_certification',notice_source='user_provided_text',organizer_notice_url_unverified=True,submission_zip_sha256=digest(SUBMIT.read_bytes()),source_archive_sha256=digest(SOURCE.read_bytes()),files={},agent_or_weights_changed=False,active_training_source_changed=False)
    assert report['submission_zip_sha256']=='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
    assert report['source_archive_sha256']=='fd861f3a4f1e60e7f6b06696021561704f892194908ccfc44b3e85801103f12e'
    with zipfile.ZipFile(SUBMIT) as z,zipfile.ZipFile(SOURCE) as source:
        assert z.testzip() is None and source.testzip() is None
        data=z.read('R8ContestPyAgentSample01.py');tree=ast.parse(data)
        assert all(source.read(n)==data for n in ('repo/C0/R8ContestPyAgentSample01.py','module/r8_contest_sample/R8ContestPyAgentSample01.py'))
        active=json.loads(z.read('agent_config.json'));assert active['use_virtual_simulator'] is False
        assert not any('terminal_score_probe' in n or 'terminal_teacher' in n for n in z.namelist())
        report['active_config']={k:active[k] for k in ('use_virtual_simulator','use_image_observation','maxEnemy2DNum','use_enemy_position','use_enemy_velocity')}
        report['terminal_probe_not_in_submission']=True
        for label,body in [('submission/R8ContestPyAgentSample01.py',data),('Source/repo/H4/agent.py',source.read('repo/H4/agent.py'))]:
            t=ast.parse(body);used=calls(t)
            assert all(c['call'].split('.')[-1] in ('getTime','getElapsedTime','getEpoch','getRuler') for c in used)
            banned={n.attr for n in ast.walk(t) if isinstance(n,ast.Attribute) and n.attr in ('getAssets','getAsset','getAgents','getAgent','getMissiles','from_json','requestToKillAsset')}
            assert not banned
            report['files'][label]=dict(sha256=digest(body),manager_calls=used,explicit_enemy_internal_lookup_found=False)
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='R8ContestPyAgentSample01')
        methods={n.name:n for n in cls.body if isinstance(n,ast.FunctionDef)}
        text=ast.unparse(methods['extractEnemyObservables'])
        assert '/sensor/track' in text and '/sensor/irst/track' in text and 'sortTrack2DByAngle' in text
        assert 'allIRST.sort(key=lambda x: x[1])' in ast.unparse(methods['makeObs'])
        obs=ast.unparse(methods['makeEnemy2DObservation'])
        assert all('track.'+name+'()' in obs for name in ('dir','origin','omega')) and 'truth' not in obs
        report['irst_review']=dict(source='friend observables /sensor/irst/track',sort_basis='observed bearing angle',features=['observer_origin','direction','angular_velocity'],explicit_order_identity_matching_found=False,learned_order_effect_not_measured=True)
        report['inactive_virtual_simulator_file']=dict(present='PyVirtualSimulatorSample.py' in z.namelist(),enabled=False,removed=False)
        env=ast.parse(source.read('project/src/terminal_score_probe.py'))
        inner=next(n for n in ast.walk(env) if isinstance(n,ast.ClassDef) and n.name=='ProbedEnvironment')
        names={n.name for n in inner.body if isinstance(n,ast.FunctionDef)}
        assert 'observation' not in names and 'makeObs' not in names
        report['training_terminal_probe']=dict(references_internal_counters=True,methods=sorted(names),overrides_agent_observation=False,terminal_utility_used_for_training=True,organizer_training_scope_interpretation_unverified=True)
    report['limitations']=['静的検査と手動の入力経路確認。ASRCの動的アクセス権/全nativeコードの適合証明ではない。','終局報酬・記録器など学習環境側の禁止範囲について運営の明示回答は未取得。','将来の更新版での動作・性能互換性は未検証。']
    (HERE/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('status','submission_zip_sha256','source_archive_sha256','terminal_probe_not_in_submission','agent_or_weights_changed')},ensure_ascii=False))
if __name__=='__main__':main()
