"""型・dtype・順序を保存する観測原票。ローカル監査はdecodeせずMLをimportしない。"""
import base64,gzip,hashlib,json,math
from pathlib import Path

def pack(v):
 if v is None or type(v) in (str,bool,int):return v
 if type(v) is float:
  assert math.isfinite(v);return v
 if hasattr(v,'detach'):v=v.detach().cpu().numpy()
 if hasattr(v,'dtype') and hasattr(v,'tobytes'):
  return {'@':'array','dtype':v.dtype.str,'shape':list(v.shape),'data':base64.b64encode(v.tobytes(order='C')).decode()}
 if isinstance(v,dict):return {'@':'dict','items':[[pack(k),pack(x)] for k,x in v.items()]}
 if isinstance(v,(tuple,list)):return {'@':'tuple' if isinstance(v,tuple) else 'list','items':[pack(x) for x in v]}
 raise TypeError('unsupported evidence type: '+str(type(v)))

def unpack(v):
 if not isinstance(v,dict):return v
 tag=v['@']
 if tag=='array':
  import numpy as np
  return np.frombuffer(base64.b64decode(v['data'],validate=True),dtype=v['dtype']).reshape(v['shape']).copy()
 if tag=='dict':return {unpack(k):unpack(x) for k,x in v['items']}
 if tag in ('tuple','list'):
  a=[unpack(x) for x in v['items']];return tuple(a) if tag=='tuple' else a
 raise ValueError('unknown type tag')

def encoded(v):return json.dumps(v,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(v):return hashlib.sha256(encoded(v)).hexdigest()
def save(path,value):
 path=Path(path);temporary=path.with_name(path.name+'.saving')
 temporary.write_bytes(encoded(value)+b'\n');temporary.replace(path)
def rng():
 import random,numpy as np,torch
 return pack((random.getstate(),np.random.get_state(),torch.get_rng_state()))
def restore_rng(state):
 import random,numpy as np,torch
 a,b,c=unpack(state);random.setstate(a);np.random.set_state(b);torch.set_rng_state(torch.from_numpy(c))
def rows(path):
 with gzip.open(path,'rt') as f:
  for line in f:yield json.loads(line)

class Stream:
 def __init__(self,path,cap):
  self.path=Path(path);self.file=gzip.open(path,'xb',compresslevel=6);self.cap=cap;self.hash=hashlib.sha256();self.count=0;self.bytes=0
 def write(self,row):
  raw=encoded(row)+b'\n';self.file.write(raw);self.file.flush();self.hash.update(raw);self.count+=1;self.bytes+=len(raw)
  if self.path.stat().st_size>self.cap:raise RuntimeError('compressed case evidence cap exceeded; partial invalid case retained')
 def close(self):
  self.file.close();return dict(rows=self.count,uncompressed_bytes=self.bytes,uncompressed_sha256=self.hash.hexdigest(),compressed_bytes=self.path.stat().st_size)
