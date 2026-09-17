"""固定H4を対照とする役割比較と、時間制限付き夜間Notebookを生成する。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
prior = json.loads((ROOT / 'kaggle_nb/notebooks/h4_near_lane.ipynb').read_text())
codes = [''.join(c['source']) for c in prior['cells'] if c['cell_type'] == 'code']
fixed = ROOT / 'experiments/2026-09-15_h4-confirmation/recovered/h4_confirm_20260915T051504Z_c189c9/B_h4'
policy = (fixed / '__init__.py').read_text()
policy = policy.replace('        self.flanked = set()', '''        self.innerRole = (args or {}).get("innerRole", "attack")
        if self.innerRole not in ("attack", "flank", "defend"):
            raise ValueError("Unknown innerRole")
        self.innerDefender = RoleBasedPolicy(dict(args or {}, numAttackers=0))
        self.flanked = set()''')
policy = policy.replace('        action = super().step(', '''        if int(observation["own"][8]) in (2, 3) and self.innerRole == "defend":
            return self.innerDefender.step(observation, reward, done, info,
                                           agentFullName, observation_space, action_space)
        action = super().step(''')
policy = policy.replace('if idx not in (1, 4):', 'if idx not in (1, 4) and self.innerRole != "flank":')
policy = policy.replace('lane = -90.0 if idx == 1 else 90.0', 'lane = -90.0 if idx <= 2 else 90.0')
policy = policy.replace('# 2・3号機は元のアタッカーのまま。敵を引きつける効果は実測で確かめる。',
                        '# 中央2機の役割だけをattack/flank/defendで切り替える。')
(HERE / 'role_policy.py').write_text(policy)
old_policy = (ROOT / 'experiments/2026-09-16_h4-near-lane/lane_policy.py').read_text()
assert old_policy in codes[2]
codes[2] = codes[2].replace(old_policy, policy).replace('LANE_SOURCE', 'ROLE_SOURCE')
codes[2] = codes[2].replace("'h4_lane_'", "'h4_overnight_'").replace("phase='near_initial_lane'", "phase='overnight_roles'")
codes[2] = codes[2].replace("('A_h4', 'B_near_lane')", "('A_h4', 'B_all_flank', 'C_inner_defend')")
codes[2] = codes[2].replace("    if label == 'B_near_lane':\n        params['nearInitialLane'] = True",
                          "    if label != 'A_h4':\n        params['innerRole'] = 'flank' if label == 'B_all_flank' else 'defend'")
assert 'nearInitialLane' not in codes[2] and 'B_near_lane' not in codes[2]
codes[0] = '''# Save & Run Allで新しいセッションを開始してください。
import os, time
import psutil
# セル4開始時ではなくNotebookカーネルの起動時刻から予算を数える。
SESSION_STARTED_AT = psutil.Process(os.getpid()).create_time()
SESSION_BUDGET_SECONDS = 8 * 3600
print('対戦はカーネル起動から8時間まで。9時間上限に1時間の余裕を確保。')
''' + codes[0]
codes[2] = "assert 'SESSION_STARTED_AT' in globals(), '夜間版セル1からSave & Run Allしてください'\n" + codes[2]
codes[3] = (HERE / 'evaluate_cell.py').read_text()
intro = (HERE / 'plan.md').read_text()
nb = dict(nbformat=4, nbformat_minor=4, metadata=prior['metadata'],
          cells=[dict(cell_type='markdown', metadata={}, source=intro.splitlines(True))])
md = intro
for i, code in enumerate(codes, 1):
    compile(code, f'cell{i}', 'exec')
    nb['cells'].append(dict(cell_type='code', metadata={}, execution_count=None, outputs=[], source=code.splitlines(True)))
    md += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
(ROOT / 'kaggle_nb/notebooks/h4_overnight.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n')
(ROOT / 'kaggle_nb/notebooks/h4_overnight_cells.md').write_text(md)
(ROOT / 'kaggle_nb/notebooks/h4_overnight_cell4.py').write_text(codes[3])
print('Generated overnight notebook / cells / cell4; all cells compile.')
