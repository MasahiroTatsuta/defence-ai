"""判定の単位（Gブロック4組の差＋Hブロック4戦の得点−0.5、計8値の平均）のばらつきを、S2探索720（20job）の実データで見積もる。
F1の戦数を決めるためだけに使う。S2の判定とは無関係。"""
import glob,json,math,statistics as st
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];S2=ROOT/'experiments/2026-11-17_s2-exploration'


def main():
    R=[]
    for acc in sorted(glob.glob(str(S2/'accepted/*.json'))):
        for c in json.loads(Path(acc).read_text())['checks']:
            k=c['card'];R.append(dict(job=k['job'],block=k['block'],opp=k['opponent'],color=k['color'],var=k['variant'],s=c['scores'][k['color']]))
    for arm in ('S2a','S2b','S2c','S2d'):
        units=[]
        for j in range(20):
            G={(x['opp'],x['color'],x['var']):x['s'] for x in R if x['job']==j and x['block']=='G'}
            gd=[G[(o,c,arm)]-G[(o,c,'S1a')] for o in ('B26','A25') for c in ('Red','Blue')]
            hv=[x['s']-.5 for x in R if x['job']==j and x['block']=='H' and x['var']==arm]
            assert len(gd)==len(hv)==4;units.append(st.mean(gd+hv))
        sd=st.stdev(units)
        print(f'{arm}: unit mean {st.mean(units):+.4f} SD {sd:.4f} -> SE n=45 {sd/math.sqrt(45):.4f}, n=60 {sd/math.sqrt(60):.4f}')


if __name__=='__main__':main()
