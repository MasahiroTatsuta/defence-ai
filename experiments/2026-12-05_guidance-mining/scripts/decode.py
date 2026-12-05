import base64,json,lzma,sys
import numpy as np
def unpack(o):
    if isinstance(o,dict) and '@' in o:
        t=o['@']
        if t=='tuple':return tuple(unpack(x) for x in o['items'])
        if t=='list':return [unpack(x) for x in o['items']]
        if t=='dict':return {k:unpack(v) for k,v in o['items']}
        if t=='array':return np.frombuffer(base64.b64decode(o['data']),dtype=np.dtype(o['dtype'])).reshape(o['shape'])
        raise ValueError(t)
    if isinstance(o,list):return [unpack(x) for x in o]
    if isinstance(o,dict):return {k:unpack(v) for k,v in o.items()}
    return o
if __name__=='__main__':
    path=sys.argv[1]
    with lzma.open(path,'rt') as f:
        f.readline()
        r=json.loads(f.readline())
    x=unpack(r['input'])
    print(type(x),len(x))
    for part in x:
        if isinstance(part,dict):
            for k,v in part.items():print(k,getattr(v,'shape',type(v)),getattr(v,'dtype',''))
        else:print(type(part),part if not hasattr(part,'shape') else part.shape)
    print(r['agent'],r['module'])
