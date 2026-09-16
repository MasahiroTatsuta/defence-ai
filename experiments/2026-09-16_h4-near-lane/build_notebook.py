"""完走した経由点比較セルを元に、初期位置側への経路割当だけを比較する。"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
nb = json.loads((ROOT/'kaggle_nb/notebooks/h4_direct_route.ipynb').read_text())
codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
previous = (ROOT/'experiments/2026-09-15_h4-direct-route/route_policy.py').read_text()
source = (HERE/'lane_policy.py').read_text()
assert previous in codes[2]
codes[2] = codes[2].replace(previous, source)
codes[2] = codes[2].replace('DIRECT_SOURCE','LANE_SOURCE').replace('B_direct','B_near_lane')
codes[2] = codes[2].replace("params['skipFlankWaypoint']", "params['nearInitialLane']")
codes[2] = codes[2].replace("'h4_route_'", "'h4_lane_'").replace("phase='direct_route'", "phase='near_initial_lane'")
codes[3] = codes[3].replace('B_direct','B_near_lane').replace('経由点省略','初期位置側への割当')
codes[3] = codes[3].replace('経由点ありのH4','確定H4')
intro = (HERE/'plan.md').read_text()
nb['cells'] = [dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
for i,c in enumerate(codes,1):
    compile(c,f'cell{i}','exec')
    nb['cells'].append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=c.splitlines(True)))
(ROOT/'kaggle_nb/notebooks/h4_near_lane.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1)+'\n')
md = intro
for i,c in enumerate(codes,1):
    md += f'\n## セル{i}\n\n```python\n{c.rstrip()}\n```\n'
(ROOT/'kaggle_nb/notebooks/h4_near_lane_cells.md').write_text(md)
print('Generated h4_near_lane notebook and cells; all cells compile.')
