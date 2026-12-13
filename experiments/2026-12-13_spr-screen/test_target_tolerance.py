"""helpers/spr_verify.py（Host側）：目標点の照合は相対1e-9。exploration_0（spx2）の実測1ulp差は通し、1e-6級のずれ・NaN・要素数違いは拒否する。"""
import math,sys
sys.path.insert(0,'helpers')
import spr_verify  # noqa
def ok(rec,target):
    return len(rec)==len(target)==2 and all(math.isfinite(a) and abs(a-b)<=1e-9*max(1.,abs(b)) for a,b in zip(rec,target))
def main():
    src=open('helpers/spr_verify.py').read()
    assert "all(math.isfinite(a) and abs(a-b)<=1e-9*max(1.,abs(b)) for a,b in zip(rec['target'],target))" in src
    assert ok([121878.79311102834,104633.58785887917],(121878.79311102832,104633.58785887917))   # HK2 Red t=627
    assert ok([117091.53787597106,104067.04414447262],(117091.53787597106,104067.04414447263))   # BMR Blue t=357
    assert not ok([121878.7941,104633.58785887917],(121878.79311102832,104633.58785887917))
    assert not ok([float('nan'),1.],(1.,1.)) and not ok([1.,1.,1.],(1.,1.))
    print('target tolerance test passed: observed 1-ulp gaps accepted; 1 mm gap, NaN, length mismatch rejected')
if __name__=='__main__':main()
