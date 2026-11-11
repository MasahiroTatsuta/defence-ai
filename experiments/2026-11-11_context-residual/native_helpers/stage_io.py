"""Source531 codecを再利用。機体別の数値buffer XORは完全可逆・ML不要。"""
import base64,gzip,zlib
from codec import Stream as BaseStream,rows as base_rows,encoded

def delta(value,previous,restore=False):
 if isinstance(value,dict) and value.get('@') in ('array','array-xor'):
  if isinstance(previous,dict) and previous.get('@')=='array' and all(value.get(k)==previous.get(k) for k in ('dtype','shape')):
   a=base64.b64decode(value['data'],validate=True);b=base64.b64decode(previous['data'],validate=True)
   assert len(a)==len(b)
   if not restore or value['@']=='array-xor':
    return dict(value,**{'@':'array' if restore else 'array-xor','data':base64.b64encode(bytes(x^y for x,y in zip(a,b))).decode()})
  assert value['@']=='array','XOR buffer without its predecessor'
  return value
 if isinstance(value,dict):return {k:delta(v,previous.get(k) if isinstance(previous,dict) else None,restore) for k,v in value.items()}
 if isinstance(value,list):return [delta(v,previous[i] if isinstance(previous,list) and i<len(previous) else None,restore) for i,v in enumerate(value)]
 return value

class Stream(BaseStream):
 def __init__(self,path,cap):
  super().__init__(path,cap);self.observations={}
 def write(self,row):
  if row.get('kind')=='step':
   row=dict(row);key=(row['module'],row['agent']);original=row['input']
   alternative=delta(original,self.observations.get(key))
   def cost(value):
    coder=zlib.compressobj(level=9,zdict=self.previous.get(key,b''));return len(coder.compress(encoded(value))+coder.flush())
   use_delta=cost(alternative)<cost(original)
   row['input']=alternative if use_delta else original;row['input_codec']='xor' if use_delta else 'full';self.observations[key]=original
  return super().write(row)

def rows(path):
 previous={}
 for row in base_rows(path):
  if row['kind']=='step':
   key=(row['module'],row['agent']);mode=row.pop('input_codec')
   assert mode in ('xor','full')
   if mode=='xor':row['input']=delta(row['input'],previous.get(key),restore=True)
   previous[key]=row['input']
  yield row
