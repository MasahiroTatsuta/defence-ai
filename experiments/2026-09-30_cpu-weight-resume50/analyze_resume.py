"""既存のSE判定を維持し、重複/出所欠損/コード版混同も採否判定から除外する。"""
from collections import Counter
from analyze_weights import analyze as original_analyze


def analyze(state,spec):
    report=original_analyze(state,spec)
    report['code_transition']=dict(original_agent_sha256=spec['agent_sha256']['original'],
        eager_agent_sha256=spec['agent_sha256']['eager_dependency'],
        verified_replays=12 if state.get('resume_verified') else 0,excluded_replays=state.get('excluded_replays',0),
        note='初期化import変更をまたぐ探索比較。12カード全経路一致を根拠に引継ぎ。独立追試は同一コード版で必要。')
    report['origin_counts']=dict(Counter(r.get('provenance',{}).get('origin_key','missing') for r in state.get('matches',[])))
    report['previous_failures_preserved']=state.get('previous_failures_preserved',[])
    try:
        assert state.get('resume_verified') and state['inherited_matches']==82 and state['excluded_replays']==12
        for i,row in enumerate(state['matches']):
            assert [row[k] for k in ('phase','seed','color','opponent','candidate')]==spec['schedule'][i]
            key='original33' if i<33 else 'original48' if i<81 else 'replay_new1' if i==81 else 'current'
            origin=state['origins'][key];p=row['provenance'];mode='original' if i<81 else 'eager_dependency'
            assert p['origin_key']==key and p['origin_run']==origin['run_id']
            assert p['origin_kernel']==origin['kernel'] and p['origin_version']==origin['version']
            assert p['agent_init_sha256']==spec['agent_sha256'][mode]
            assert p['carried']==(i<82) and len(p['agent_manifest_sha256'])==64
        if report['status']=='complete_pending_recovery':
            assert report['origin_counts']==dict(original33=33,original48=48,replay_new1=1,current=50)
    except (AssertionError,KeyError,TypeError,IndexError) as exc:
        report.update(status='incomplete_not_for_selection',primary='not_evaluable',reason='出所/引継ぎ検査失敗: '+str(exc),
            groups={},comparisons={},selection_candidates=[])
    return report
