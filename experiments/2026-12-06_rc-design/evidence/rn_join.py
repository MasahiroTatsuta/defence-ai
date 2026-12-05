"""実記録で、deploy の行（s1_legal）と NN の入力（calls.jsonl.xz の同じ機体の同じ順番の step）の RNorm（friend_enemy_relative[0][target-1][2]）を突き合わせる（診断のみ）。
発射した行は「RNorm ≤ 適用した閾値」を満たすはず。RC が当たる行（低い・護衛でない最後の標的、閾値 > .3）の RNorm の分布と、RC が止める発射の数も数える。
使い方：python3 -B rn_join.py <実行dir（accepted/ を持つ）> <腕> [job数]（例：experiments/2026-12-05_ev1-exploration L2）。"""
import json,lzma,glob,sys,collections,statistics as st
from pathlib import Path
sys.path.insert(0,'/Users/masahiro/dev/defence-ai/experiments/2026-12-06_pd-exploration/helpers')
from s1_reference import is_escort_track
import pd_verify
TABLE=(0.,.1,.2,.3,.4,.5)
def rn_rows(packed):
    obs=packed['items'][0];items=dict(obs['items'])
    shape,vals=pd_verify._array(items['friend_enemy_relative'])
    mshape,mask=pd_verify._array(dict(items['observation_mask']['items'])['friend_enemy_relative'])
    assert list(shape)==[5,5,6] and list(mshape)==[5,5],(shape,mshape)
    return [(vals[(0*5+k)*6+2] if mask[0*5+k]==1.0 else None) for k in range(5)]
run=sys.argv[1];arm=sys.argv[2];jobs=int(sys.argv[3]) if len(sys.argv)>3 else 99
stats=collections.defaultdict(lambda:collections.Counter());worst=0.;n_launch=0
for f in sorted(glob.glob(run+'/accepted/*.json'))[:jobs]:
    root=Path(json.load(open(f))['output_root'])/'matches'
    for m in sorted(root.iterdir()):
        c=json.load(open(m/'card.json'))
        if c['block']!='G' or c['variant']!=arm:continue
        legal=[json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz')]
        actors={r['agent'] for r in legal}
        nn=collections.defaultdict(list)
        for l in lzma.open(m/'calls.jsonl.xz'):
            r=json.loads(l)
            if r['kind']=='step' and r['agent'] in actors:nn[r['agent']].append(rn_rows(r['input']))
        seen=collections.Counter();S=stats[c['opponent']];S['matches']+=1
        for r in legal:
            if r.get('kind')!='deploy':continue
            rn=nn[r['agent']][seen[r['agent']]];seen[r['agent']]+=1
            a=r['applied_action'];tg=int(a['target']);th=TABLE[int(a['shotThreshold'])]
            if r['launch_flag']:
                n_launch+=1
                x=rn[tg-1];assert x is not None,('launch without NN RNorm',m,r['input']['t'])
                worst=max(worst,x-th)
                if x>th+1e-4:S['launch_above_threshold']+=1
            if tg<1 or tg>len(r['input']['enemies']):continue
            p,v=r['input']['enemies'][tg-1]
            if is_escort_track(p,v) or -p[2]>=8000 or int(a['shotThreshold'])<=3:continue
            S['rc_rows']+=1;x=rn[tg-1]
            if x is None:S['rc_no_rn']+=1;continue
            if x<=.3:S['rc_rn_le_cap']+=1
            elif x<=th:S['rc_rn_in_band']+=1;S['rc_blocked_launch']+=bool(r['launch_flag'])
            else:S['rc_rn_above_th']+=1
        for a,k in seen.items():assert k==len(nn[a]),(m,a,k,len(nn[a]))
print('launch rows',n_launch,'max (RNorm - threshold) on launch rows',worst)
for o,S in sorted(stats.items()):
    n=S['matches'];print(o,{k:(round(v/n,2) if k!='matches' else v) for k,v in sorted(S.items())})
