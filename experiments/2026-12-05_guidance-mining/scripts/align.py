import json,lzma,sys
sys.path.insert(0,'/private/tmp/claude-501/s/948434886420/scratchpad/guid')
from decode import unpack
d=sys.argv[1]
calls=[];legal=[]
with lzma.open(d+'/calls.jsonl.xz','rt') as f:
    f.readline()
    for line in f:
        r=json.loads(line)
        calls.append((r['module'],r['agent'],r.get('neural')))
with lzma.open(d+'/s1_legal.jsonl.xz','rt') as f:
    for line in f:
        r=json.loads(line);legal.append((r['module'],r['agent'],r['input']['t'],r['input']['own']))
sub=[c for c in calls if c[0].startswith('SubmissionAgent')]
print(len(calls),len(sub),len(legal))
mism=sum(a[1]!=b[1] for a,b in zip(sub,legal))
print('agent mismatches in order',mism)
import collections
print(collections.Counter(c[0] for c in calls))
print(legal[:6])
