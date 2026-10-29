"""凍結losses.pyの実関数をscalar演算スタブで実行。torch/NNを起動しない。"""
import ast,operator,sys,unittest,zipfile
from collections import deque
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class T:
 def __init__(self,v):self.v=v
 def size(self,dim):assert dim==1;return len(self.v)
 def __getitem__(self,k):return T(self.v[k[1]])
 def op(self,b,fn):
  b=b.v if isinstance(b,T) else b
  def f(a,b):
   if isinstance(a,list):return [f(x,y) for x,y in zip(a,b)] if isinstance(b,list) else [f(x,b) for x in a]
   if isinstance(b,list):return [f(a,y) for y in b]
   return fn(a,b)
  return T(f(self.v,b))
 def __add__(self,b):return self.op(b,operator.add)
 __radd__=__add__
 def __sub__(self,b):return self.op(b,operator.sub)
 def __mul__(self,b):return self.op(b,operator.mul)
 __rmul__=__mul__
class Torch:
 @staticmethod
 def max(a,b):return a.op(b,max)
 @staticmethod
 def stack(xs,dim):assert dim==1;return T([x.v for x in xs])
class Tests(unittest.TestCase):
 def test_actual_upgo_may_hide_lower_terminal_target_on_valid_actor_rows(self):
  with zipfile.ZipFile(ROOT/'experiments/2026-10-29_o1-raw-live/bundles/o1_raw_learning_sources.zip') as z:s=z.read('repo/handyrl/losses.py').decode()
  nodes=[n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name in ('upgo','temporal_difference')];ns=dict(torch=Torch,deque=deque);exec(compile(ast.Module(body=nodes,type_ignores=[]),'frozen_losses','exec'),ns)
  values=T([1.5,1.5,1.5]);old=T([1.,1.,1.]);new=T([.5,.5,.5])
  _,a=ns['upgo'](values,old,None,1.,1.);_,b=ns['upgo'](values,new,None,1.,1.)
  self.assertEqual(a.v[:2],b.v[:2]);self.assertNotEqual(a.v[-1],b.v[-1])
  td1,_=ns['temporal_difference'](values,old,None,1.,1.);td2,_=ns['temporal_difference'](values,new,None,1.,1.);self.assertNotEqual(td1.v[:2],td2.v[:2])
  _,positive=ns['upgo'](values,T([2.2]*3),None,1.,1.);self.assertNotEqual(a.v[:2],positive.v[:2])
  self.assertFalse(any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))
if __name__=='__main__':unittest.main()
