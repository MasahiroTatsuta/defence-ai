"""完走した夜間版から、方策を固定した相手変更の確認セルを生成する。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
prior = json.loads((ROOT/'kaggle_nb/notebooks/h4_overnight.ipynb').read_text())
codes = [''.join(c['source']) for c in prior['cells'] if c['cell_type']=='code']
prepare = codes[2]
a=prepare.index("ROLE_SOURCE = r'''")
b=prepare.index('\nfor name, digest in EXPECTED_BASE.items():',a)
prepare=prepare[:a]+prepare[b:]
prepare=prepare.replace("('A_h4', 'B_all_flank', 'C_inner_defend')", "('A_benchmark', 'B_legacy', 'C_mirror')")
prepare=prepare.replace("    if label != 'A_h4':\n        params['innerRole'] = 'flank' if label == 'B_all_flank' else 'defend'\n",'')
prepare=prepare.replace("H4_SOURCE if label == 'A_h4' else ROLE_SOURCE",'H4_SOURCE')
prepare=prepare.replace("AGENTS['A_h4']", "AGENTS['A_benchmark']")
prepare=prepare.replace("'h4_overnight_'", "'h4_cross_'").replace("phase='overnight_roles'","phase='cross_opponents'")
prepare += '''
# 3条件とも同一H4を使う。旧版は未変更のBASE、同型戦は凍結コピー。
for path in AGENTS.values():
    for name,digest in EXPECTED_H4.items():
        assert hashlib.sha256((path/name).read_bytes()).hexdigest()==digest
OPPONENTS = {'A_benchmark':'Agents/BenchMark', 'B_legacy':str(BASE),
             'C_mirror':str(AGENTS['A_benchmark'])}
manifest['opponents'] = OPPONENTS
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
'''
assert 'ROLE_SOURCE' not in prepare and 'innerRole' not in prepare
evaluation=codes[3]
evaluation=evaluation.replace("('A_h4', 'B_all_flank', 'C_inner_defend')", "('A_benchmark', 'B_legacy', 'C_mirror')")
evaluation=evaluation.replace("max_main_matches=800", "max_main_matches=600")
evaluation=evaluation.replace("'--opponent-module-path', 'Agents/BenchMark'", "'--opponent-module-path', OPPONENTS[label]")
evaluation=evaluation.replace("manifest.update(screen_rounds=list(SCREEN_ROUNDS), confirm_rounds=list(CONFIRM_ROUNDS),", "manifest.update(screen_rounds=list(SCREEN_ROUNDS),")
evaluation=evaluation.replace("                screening_threshold_se=2.24, confirmation_threshold_se=2.0)", "                diagnostic_threshold_se=3.0)")
evaluation=evaluation.replace("CONFIRM_ROUNDS = (20, 20, 10)        # 1条件・1陣営あたり50戦\n",'')
# 新候補の選別・追試は行わず、同じH4の相手別の値を報告する。
a=evaluation.index('    comparisons = {label: compare(')
b=evaluation.index("\nsave(OUT / 'summary.json', state)\ntry:",a)
evaluation=evaluation[:a]+'''    report = dict(complete=True, adoption_decision=False, results={})
    for label, matches in rows.items():
        total = stats(matches)
        colors = {c:stats([m for m in matches if m['color']==c]) for c in ('Red','Blue')}
        diff = colors['Red']['mean']-colors['Blue']['mean']
        se = math.hypot(colors['Red']['se'],colors['Blue']['se'])
        result = dict(opponent=OPPONENTS[label], total=total, by_color=colors,
                      red_minus_blue=diff, color_difference_se=se,
                      color_diagnostic_flag=abs(diff)>3*se)
        if label=='C_mirror':
            result['mirror_mean_minus_half']=total['mean']-0.5
            result['mirror_diagnostic_flag']=abs(total['mean']-0.5)>3*total['se']
        report['results'][label]=result
    save(OUT/'cross_opponents.json',report)
    print('相手別の確認結果:',json.dumps(report,ensure_ascii=False),flush=True)
    state.update(status='complete',stop_reason='相手別の600戦を完了。方策変更の採用判定は行わない')
''' + evaluation[b:]
# 使わなくなった改善比較関数も除去。
a=evaluation.index('def compare(')
b=evaluation.index('def check_round_budget(',a)
evaluation=evaluation[:a]+evaluation[b:]
intro=(HERE/'plan.md').read_text()
codes=[codes[0],codes[1],prepare,evaluation]
nb=dict(nbformat=4,nbformat_minor=4,metadata=prior['metadata'],
        cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))])
md=intro
for i,c in enumerate(codes,1):
    compile(c,f'cell{i}','exec')
    nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=c.splitlines(True)))
    md+=f'\n## セル{i}\n\n```python\n{c.rstrip()}\n```\n'
(ROOT/'kaggle_nb/notebooks/h4_cross_opponents.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1)+'\n')
(ROOT/'kaggle_nb/notebooks/h4_cross_opponents_cells.md').write_text(md)
print('Generated cross-opponent CPU notebook; all 4 cells compile.')
