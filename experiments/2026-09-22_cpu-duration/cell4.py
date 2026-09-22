"""Notebook cell 4: 2 checkpoints × 2 opponents × 2 colors × 10 repeats."""
import math
import statistics

assert state['status'] == 'ready_to_evaluate'
state['status'] = 'evaluating'
save(OUT/'summary.json', state)

def aggregate():
    groups = {}
    for model in ('CpuCheckpoint', 'CpuShort'):
        for opponent in ('BenchMark', 'H4'):
            for color in ('all', 'Red', 'Blue'):
                rows = [r for r in state['matches'] if r['model'] == model and
                        r['opponent'] == opponent and (color == 'all' or r['color'] == color)]
                scores = [r['score'] for r in rows]
                groups[f'{model}/{opponent}/{color}'] = dict(
                    n=len(rows), mean=statistics.mean(scores) if scores else None,
                    se=statistics.stdev(scores)/math.sqrt(len(scores)) if len(scores)>1 else None,
                    **{k:sum(r['outcome']==k for r in rows) for k in ('win','loss','draw')})
    comparisons = {}
    for opponent in ('BenchMark', 'H4'):
        a, b = [groups[f'{m}/{opponent}/all'] for m in ('CpuCheckpoint','CpuShort')]
        if a['se'] is not None and b['se'] is not None:
            delta = a['mean']-b['mean']
            se = math.hypot(a['se'], b['se'])
            comparisons[opponent] = dict(delta=delta, combined_se=se,
                delta_in_se=delta/se if se else None,
                complete=a['n']==b['n']==20)
    return dict(groups=groups, comparisons=comparisons,
        note='探索評価。2 SE超でも独立追試前に採用しない。異なる初期学習runの比較。')

try:
    stopped = False
    for repeat in range(10):
        # 8戦単位で全条件を交互に測る。最初の8戦を疎通確認として兼用。
        for opponent, opponent_path in [('BenchMark','Agents/BenchMark'), ('H4','H4')]:
            for color in ('Red','Blue'):
                models = ('CpuCheckpoint','CpuShort') if repeat % 2 == 0 else ('CpuShort','CpuCheckpoint')
                for model in models:
                    if time.monotonic() + 11*60 >= DEADLINE:
                        stopped = True
                        break
                    dest = OUT/'matches'/f'{repeat}_{model}_{opponent}_{color}'
                    dest.mkdir(parents=True)
                    state['active_match'] = str(dest.relative_to(OUT))
                    save(OUT/'summary.json', state)
                    elapsed = run([PY,str(PAYLOAD/'helpers/validate_instrumented.py'),str(dest/'metrics.json'),
                        '--myagent-module-path',model,'--opponent-module-path',opponent_path,
                        '--color',color,'--num-validation','1','--make-log','0',
                        '--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],
                        dest/'match.log', timeout=10*60, deadline=DEADLINE, cwd=REPO, env=env)
                    result = check_result(dest, color)
                    result.update(model=model, opponent=opponent, repeat=repeat,
                        elapsed_seconds=elapsed, directory=str(dest.relative_to(OUT)))
                    state['matches'].append(result)
                    save(OUT/'summary.json', state)
                    save(OUT/'aggregate.json', aggregate())
                    print('完走',len(state['matches']),'/ 80:',model,opponent,color,
                          'score=',round(result['score'],4), flush=True)
                if stopped: break
            if stopped: break
        if stopped: break
    if stopped:
        state.update(status='budget_exhausted', reason='8時間期限前に新規対戦を停止。未完了なので判定保留。')
    else:
        assert len(state['matches']) == state['planned_matches'] == 80
        state.update(status='passed', note='80戦の探索評価完了。独立追試・オフライン提出検査は未実施。')
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json', state)
    save(OUT/'aggregate.json', aggregate())
    print('結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT)
