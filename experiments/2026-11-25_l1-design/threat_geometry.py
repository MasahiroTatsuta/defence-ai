"""L1設計の見込み2：自軍護衛へ向かう脅威の来る方向と、護衛の前方の点（守りの位置）からの距離（新しい対戦0、判定に使わない）。
記録は offense.py と同じ2,520陣営試合（合法記録 s1_legal、提出側の陣営）。
「脅威」：相手護衛と識別できない航跡で、自軍護衛対象機から水平150km以内、かつ護衛への水平の接近速度が150m/s超（d2_reference.incoming と同じ接近の式、x<0 の条件は外す）。
各試合の最後の300秒のフレームで、脅威の護衛からの距離・方位（自チーム座標、0°＝相手側の正面）と、守りの位置 S_D＝護衛＋(D,0) からの水平距離（D＝20/40/60km）を集める。
あわせて、そのフレームで弾のある支援機のうち S_40 に最も近い機体の S_40 からの距離（実際の記録＝守りが無いとき）を集める。入力は合法観測だけ。"""
import json,lzma,math,sys
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from offense import matches,frames_of,H,is_escort_track
Ds=(20000.,40000.,60000.)
def one(d,m):
    card=json.loads((m/'card.json').read_text());chk=json.loads((m/'check.json').read_text())
    fr=frames_of(m);ts=sorted(fr)
    if not ts:return None
    team=next(iter(fr[ts[0]].values()))['team'];s=chk['scores'][team]
    res='win' if s>0.5 else ('draw' if s==0.5 else 'loss');T=ts[-1]
    thr=[];gdist=[]
    for t in ts:
        r=next(iter(fr[t].values()));inp=r['input'];esc=inp['escort']['p'];ex,ey=float(esc[0]),float(esc[1])
        strikers=r['decision'].get('strikers') or []
        sup=[f for f in inp['friends'] if f['name'] not in strikers and f['ammo']>0]
        if t>=T-300 or t in (300,600,900):
            gdist.append((t,min((H(f['p'],(ex+40000.,ey)) for f in sup),default=None)))
        if t<T-300:continue
        for p,v in inp['enemies']:
            if is_escort_track(p,v):continue
            dx,dy=float(p[0])-ex,float(p[1])-ey;dist=math.hypot(dx,dy)
            if dist>150000. or dist<=0:continue
            closing=-(float(v[0])*dx+float(v[1])*dy)/dist
            if closing<=150.:continue
            thr.append((t,round(dx),round(dy),round(dist),round(math.degrees(math.atan2(dy,dx)),1),[round(math.hypot(dx-D,dy)) for D in Ds]))
    return dict(dir=d.split('/')[-1],block=card['block'],variant=card['variant'],opponent=card['opponent'],res=res,T=T,threats=thr,gdist=gdist)
if __name__=='__main__':
    out=[x for d,m in matches() if (x:=one(d,m))]
    json.dump(out,lzma.open(HERE/'threat_geometry.json.xz','wt'))
    print(len(out))
