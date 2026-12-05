"""相手戦闘機への発射を、標的の高度帯（4km未満・4〜8km・8km以上）× RNorm 帯に分け、命中確率を陣営試合の命中数への非負最小二乗で推定（全相手まとめ、診断のみ）。
入力（RTM）は experiments/2026-12-04_random-trial-mining の extract.py・build.py が作る抽出（teams_*.jsonl・derived/teamshots_*.json）で、セッションの一時領域に置いた（Git対象外）。再実行するときは先にその2つを同じ置き場で実行する。出力は同名の .out。"""
import glob,json
import numpy as np,pandas as pd
from scipy.optimize import lsq_linear
RTM='/private/tmp/claude-501/s/948434886420/scratchpad/rtm';DER=RTM+'/derived'
rows=[json.loads(l) for f in sorted(glob.glob(RTM+'/teams_*.jsonl')) for l in open(f)]
T=pd.DataFrame([r for r in rows if 'error' not in r]);ts={}
for f in sorted(glob.glob(DER+'/teamshots_*.json')):ts.update({int(k):v for k,v in json.load(open(f)).items()})
T['our_shots']=T['mid'].map(ts);T=T[(T['our_shots']<=T['launched'])&T['hits'].notna()&T['our_shots'].notna()].copy()
S=pd.concat([pd.read_csv(f,usecols=['mid','role','tg_esc','tg_rn','tg_alt']) for f in sorted(glob.glob(DER+'/*_shots.csv.gz'))],ignore_index=True)
S['tg_rn']=pd.to_numeric(S['tg_rn'],errors='coerce');S['tg_alt']=pd.to_numeric(S['tg_alt'],errors='coerce');S=S[S['mid'].isin(T['mid'])]
def ab(a):
    if a!=a:return 'altunk'
    return 'lo' if a<4000 else 'mid' if a<8000 else 'hi'
def rb(x):
    if x!=x:return 'unk'
    return '<=.1' if x<=.1 else '.1-.2' if x<=.2 else '.2-.3' if x<=.3 else '.3-.5'
esc=S['tg_esc'].fillna(0).astype(int)==1
S['cat']=np.where(esc,'esc',('ftr|'+S['tg_alt'].apply(ab)+'|'+S['tg_rn'].apply(rb)).values)
miss=T[T['launched']>T['our_shots']]
extra=[dict(mid=r.mid,cat='unobs') for r in miss.itertuples() for _ in range(int(r.launched-r.our_shots))]
S=pd.concat([S[['mid','cat']],pd.DataFrame(extra)],ignore_index=True)
labels=sorted(S['cat'].unique())
C=S.groupby(['mid','cat']).size().unstack(fill_value=0).reindex(columns=labels,fill_value=0).reindex(T['mid'].values,fill_value=0)
keep=[l for l in labels if C[l].sum()>=50];A=C[keep].values.astype(float);b=T['hits'].values.astype(float)
x=lsq_linear(A,b,bounds=(0,1),method='bvls').x
rng=np.random.default_rng(0);xs=[lsq_linear(A[i],b[i],bounds=(0,1),method='bvls').x for i in (rng.integers(0,len(b),len(b)) for _ in range(100))]
se=np.std(xs,axis=0)
for j,l in enumerate(keep):print(f'{l:20s} per_match {A[:,j].sum()/len(b):.3f} p_hit {x[j]:.3f} ± {se[j]:.3f}')
# share of fighter shots by target altitude for each opponent
S2=pd.concat([pd.read_csv(f,usecols=['mid','opp','tg_esc','tg_alt','tg_rn']) for f in sorted(glob.glob(DER+'/*_shots.csv.gz'))],ignore_index=True)
S2=S2[S2['tg_esc'].fillna(0).astype(int)==0];S2['ab']=pd.to_numeric(S2['tg_alt'],errors='coerce').apply(ab)
print(S2.groupby('opp')['ab'].value_counts(normalize=True).unstack().round(2).to_string())
