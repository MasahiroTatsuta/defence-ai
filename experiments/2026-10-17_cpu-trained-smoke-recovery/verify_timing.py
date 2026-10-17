"""実失敗の項目未取得を明示し、分解記録が上限を緩めないことを検査。"""
import ast,math,random
from pathlib import Path
from timing_components import components
p=Path(__file__).resolve().parent
for f in p.glob('*.py'):ast.parse(f.read_text())
assert components(1.,1.,.1,.1,.1,.1,.1)['legacy_upper_bound']==1.+1.+.1+.1+.1+.1+.1
assert not components(3.,0,0,0,0,0,0)['under_unchanged_three_seconds']
assert not components(1.115260628,3.273931122,0,0,0,0,0)['under_unchanged_three_seconds']
for v in (float('nan'),float('inf'),-.001):
 try:components(v,0,0,0,0,0,0)
 except ValueError:pass
 else:raise AssertionError('invalid duration accepted')
state=random.getstate();components(.2,.1,.1,0,0,0,0);assert random.getstate()==state
print('項目保持/3秒境界/実失敗合計/不正値/RNG不変: 5群合格。分解内訳のnative実測は未実行。')
