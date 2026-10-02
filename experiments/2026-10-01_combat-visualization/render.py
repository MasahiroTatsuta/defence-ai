"""検査済み診断ログから3Dリプレイ/MP4を作る。対戦や学習は実行しない。"""
import argparse
import bisect
import gzip
import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPERIMENT = ROOT / 'experiments/2026-09-30_b42-l50-fresh'
RED = (247, 113, 125)
BLUE = (98, 186, 255)
WHITE = (231, 239, 249)
MUTED = (152, 177, 200)
JP_FONT = '/Library/Fonts/Arial Unicode.ttf'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def aircraft_mesh(escort=False):
    """架空ジェットの参考外観。座標はkm、機首+x、右翼+y、上+z。"""
    vertices, faces = [], []
    def face(points, material=0):
        first = len(vertices)
        vertices.extend(points)
        for i in range(1, len(points)-1):
            faces.append([first, first+i, first+i+1, material])
    rings = [(-7, .75), (-5, 1.1), (-1, 1.0), (3, .8), (6, .46), (8, 0.02)]
    if escort:
        rings = [(-15, .8), (-12, 1.6), (-5, 1.65), (7, 1.6), (12, 1.1), (15, .1)]
    for (x,r),(xx,rr) in zip(rings,rings[1:]):
        for j in range(10):
            a,b = j*math.tau/10,(j+1)*math.tau/10
            face([(x,r*math.cos(a),r*math.sin(a)),(xx,rr*math.cos(a),rr*math.sin(a)),
                  (xx,rr*math.cos(b),rr*math.sin(b)),(x,r*math.cos(b),r*math.sin(b))])
    for sign in (-1,1):
        wing = [(2,.75*sign,0),(-2,5.1*sign,-.05),(-4.1,5.1*sign,-.05),(-3.8,.75*sign,0)]
        tail = [(-4,.65*sign,.1),(-6.7,2.5*sign,.1),(-7.4,2.5*sign,.1),(-7,.65*sign,.1)]
        if escort:
            wing = [(1,1.5*sign,0),(-6,14*sign,-.2),(-8,14*sign,-.2),(-7,1.5*sign,0)]
            tail = [(-10,.8*sign,.4),(-14,5*sign,.4),(-15,5*sign,.4),(-14,.8*sign,.4)]
        face(wing,1); face(tail,1)
        face([(x,y,z-.15) for x,y,z in wing],0)
        face([(-3,sign*.8,-.35),(1,sign*.65,-.45),(-.6,sign*1.15,-1.0),(-3,sign*1.2,-.9)],2)
    fin = [(-3,0,.8),(-5.6,0,3.0),(-7.2,0,3.0),(-7.1,0,.7)]
    if escort:
        fin = [(-9,0,1),(-12,0,6),(-15,0,6),(-15,0,1)]
    face(fin,1)
    if not escort:
        face([(1,-.48,.8),(4,-.32,.65),(3,0,1.65),(.7,0,1.65)],3)
        face([(1,.48,.8),(4,.32,.65),(3,0,1.65),(.7,0,1.65)],3)
        face([(-7,math.cos(a)*.65,math.sin(a)*.65) for a in np.linspace(0,math.tau,11)[:-1]],2)
    return dict(vertices=(np.array(vertices)/1000).tolist(), faces=faces)


def compact_run(candidate, seed, color):
    report = read(EXPERIMENT/'part4_recovery_report.json')
    run = EXPERIMENT/'recovered'/report['run_id']
    summary = read(run/'summary.json')
    row = next(r for r in summary['matches'] if r['candidate']==candidate and r['seed']==seed
               and r['color']==color and r['opponent']=='H4' and r['phase']=='evaluation')
    folder = run/row['directory']
    for name,digest in row['provenance']['files_sha256'].items():
        assert sha(folder/name)==digest, name
    initial = read(folder/'trace_manifest.json')
    frames, events, seen = [], [], set()
    previous = None
    with gzip.open(folder/'trace.jsonl.gz','rt') as stream:
        for line in stream:
            state = json.loads(line)['state']
            fighters = {}
            decisions = {k:v for group in state['decisions'].values() for k,v in group.items()}
            for name,obj in state['fighters'].items():
                decision = decisions.get(name,{})
                firing = decision.get('Fire',[False,{}])
                fighters[name] = dict(p=[obj['pos'][0]/1000,obj['pos'][1]/1000,-obj['pos'][2]/1000],
                    v=[obj['vel'][0]/1000,obj['vel'][1]/1000,-obj['vel'][2]/1000],
                    alive=obj['alive'], team=obj['team'], ammo=obj['remaining_missiles'],
                    warning=bool((obj.get('mws') or {}).get('track',[])),
                    fire=bool(firing[0]), target=firing[1].get('truth') if firing[0] else None)
                if previous is not None and previous['fighters'][name]['alive'] and not obj['alive']:
                    events.append(dict(t=state['time'],kind='loss',asset=name,
                                       text=name.split('/')[-1]+' 機体喪失'))
            missiles = {}
            for name,obj in state['missiles'].items():
                missiles[name] = dict(p=[obj['pos'][0]/1000,obj['pos'][1]/1000,-obj['pos'][2]/1000],
                    v=[obj['vel'][0]/1000,obj['vel'][1]/1000,-obj['vel'][2]/1000],
                    alive=obj['alive'],team=obj['team'],target=(obj.get('target') or {}).get('truth'),
                    mode=obj['mode'], launch=obj['launched_time']['value'])
                if name not in seen:
                    target=missiles[name]['target'];parent=name.rsplit('/',1)[0]
                    event=dict(t=obj['launched_time']['value'],observed_t=state['time'],kind='launch',
                               asset=parent,missile=name,target=target,
                               text=parent.split('/')[-1]+' 発射 → '+str(target).split('/')[-1])
                    if target in state['fighters'] and parent in state['fighters']:
                        a=state['fighters'][parent]['pos'];b=state['fighters'][target]['pos']
                        event.update(range_km=math.dist(a,b)/1000,altitude_advantage_km=(b[2]-a[2])/1000)
                    events.append(event);seen.add(name)
            frames.append(dict(t=state['time'],fighters=fighters,missiles=missiles))
            previous=state
    assert len(frames)==initial['frames'] and frames[0]['t']==0
    for i,f in enumerate(frames):
        for name,a in f['fighters'].items():
            j,k=max(0,i-1),min(len(frames)-1,i+1)
            va=np.array(frames[j]['fighters'][name]['v']);vb=np.array(frames[k]['fighters'][name]['v'])
            angle=math.atan2(vb[1],vb[0])-math.atan2(va[1],va[0])
            angle=(angle+math.pi)%math.tau-math.pi
            dt=frames[k]['t']-frames[j]['t']
            bank=math.atan2(np.linalg.norm(a['v'][:2])*1000*angle/max(dt,.01),9.80665)
            a['bank']=float(np.clip(bank,-math.pi/3,math.pi/3))
    return dict(candidate=candidate,seed=seed,color=color,opponent='H4',
        run_id=report['run_id'],directory=str(folder.relative_to(ROOT)),weight_sha256=row['weight_sha256'],
        trace_file_sha256=sha(folder/'trace.jsonl.gz'),initial_state_sha256=initial['initial_state_sha256'],
        score=row['score'],outcome=row['outcome'],end_reason=row['end_reason'],duration=frames[-1]['t'],
        own_missiles_fired=row['own_missiles_fired'],own_fighters_alive=row['own_fighters_alive'],own_escort_alive=row['own_escort_alive'],
        frames=frames,events=sorted(events,key=lambda e:e['t']),
        overall_score=read(EXPERIMENT/'final_analysis.json')['groups'][candidate]['H4']['seed_balanced_score'])


def sample(run,time):
    frames=run['frames'];time=min(time,run['duration'])
    i=min(len(frames)-1,max(0,bisect.bisect_right([f['t'] for f in frames],time)-1))
    a,b=frames[i],frames[min(i+1,len(frames)-1)]
    f=(time-a['t'])/max(.01,b['t']-a['t'])
    groups={}
    for kind in ('fighters','missiles'):
        groups[kind]={}
        for name,obj in a[kind].items():
            other=b[kind].get(name,obj)
            item=dict(obj)
            # 消失をまたぐ機体は飛ばさず、ログにある最後の生存座標を維持。
            if obj['alive'] and other['alive']:
                for key in ('p','v'):
                    item[key]=np.array(obj[key])*(1-f)+np.array(other[key])*f
                if 'bank' in obj:item['bank']=obj['bank']*(1-f)+other['bank']*f
            groups[kind][name]=item
    return dict(t=time,index=i,**groups)


def rotation(obj,bank=True):
    v=obj['v'];yaw=math.atan2(v[1],v[0]);pitch=math.atan2(v[2],math.hypot(v[0],v[1]))
    # local +yは右翼、+zは上。正の水平旋回（+y側）では右翼を下げる。
    roll=-obj.get('bank',0) if bank else 0
    c,s=math.cos(yaw),math.sin(yaw);cp,sp=math.cos(pitch),math.sin(pitch)
    cr,sr=math.cos(roll),math.sin(roll)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])@np.array([[cp,0,-sp],[0,1,0],[sp,0,cp]])@np.array([[1,0,0],[0,cr,-sr],[0,sr,cr]])


def camera(state,mode,phase):
    focus=state['fighters']['Red/RedF4'];p=np.array(focus['p']);r=rotation(focus,False)
    theta=phase*math.tau
    if mode=='overview':return np.array([230*math.cos(theta),230*math.sin(theta),180]),np.array([0,0,6]),160
    if mode=='top':return np.array([0,0,290]),np.array([0,0,0]),160
    if mode=='side':return p+r@np.array([.005,-.04,.009]),p,1
    if mode=='chase':return p+r@np.array([-.045,.018,.015]),p+r@np.array([.01,0,0]),1
    if mode=='front':return p+r@np.array([.045,.018,.015]),p,1
    escort=np.array(state['fighters']['Red/RedE']['p'])
    return escort+np.array([55*math.cos(theta),55*math.sin(theta),32]),escort,100


def render_scene(run,t,mode,phase,size=(1280,720)):
    w,h=size;state=sample(run,t);eye,target,scale=camera(state,mode,phase)
    look=np.asarray(target-eye,dtype=float);look/=np.linalg.norm(look)
    right=np.cross(look,[0,0,1])
    if np.linalg.norm(right)<1e-8:right=np.array([1.,0,0])
    right/=np.linalg.norm(right);up=np.cross(right,look)
    basis=np.array([right,up,look]);center=(w*.39,h*.55);focal=w*.64
    def project(points):
        points=np.atleast_2d(points);v=(points-eye)@basis.T
        xy=np.column_stack([center[0]+focal*v[:,0]/np.maximum(v[:,2],.001),center[1]-focal*v[:,1]/np.maximum(v[:,2],.001)])
        return xy,v[:,2]
    im=Image.new('RGB',(w,h),(13,25,40));d=ImageDraw.Draw(im)
    for yy in range(92,h):
        factor=(yy-92)/max(h-92,1);d.line((0,yy,int(w*.76),yy),fill=(int(17+8*factor),int(36+10*factor),int(54+9*factor)))
    def line3(points,color,width=1):
        xy,z=project(points)
        if np.all(z>.001) and np.all(np.abs(xy)<100000):
            d.line([tuple(v) for v in xy],fill=color,width=width)
    for x in range(-150,151,25):
        line3([[x,-150,0],[x,150,0]],(40,66,83))
        line3([[-150,x,0],[150,x,0]],(40,66,83))
    line3([[-150,-150,0],[150,-150,0],[150,150,0],[-150,150,0],[-150,-150,0]],(91,113,132),2)
    line3([[-150,0,0],[150,0,0]],(80,104,117),2)
    polygons=[];labels=[]
    for name,obj in state['fighters'].items():
        color=RED if obj['team']=='Red' else BLUE
        # 有限時間の軌跡。死亡した機体の位置は持続する記号で示す。
        start=max(0,state['index']-28)
        trail=[f['fighters'][name]['p'] for f in run['frames'][start:state['index']+1] if f['fighters'][name]['alive']]
        if len(trail)>1:line3(trail,tuple(int(v*.7) for v in color),2)
        xy,depth=project(obj['p'])
        x,y=xy[0]
        if depth[0]>.001 and 5<x<w*.76-5 and 96<y<h-35:
            labels.append((x,y,name.split('/')[-1],color,obj['alive'],obj['warning']))
        if not obj['alive']:continue
        mesh=MESHES['escort' if name.endswith('E') else 'fighter']
        verts=np.array(mesh['vertices'])*scale@rotation(obj).T+np.array(obj['p'])
        xy,z=project(verts)
        for ia,ib,ic,material in mesh['faces']:
            ids=[ia,ib,ic]
            if min(z[ids])<.001 or np.max(np.abs(xy[ids]))>100000:continue
            normal=np.cross(verts[ib]-verts[ia],verts[ic]-verts[ia]);normal/=max(np.linalg.norm(normal),1e-15)
            shade=.55+.45*abs(np.dot(normal,np.array([.3,-.4,.866])))
            base=[(175,192,202),color,(35,46,54),(92,182,214)][material]
            polygons.append((float(np.mean(z[ids])),[tuple(v) for v in xy[ids]],tuple(int(v*shade) for v in base)))
    for _,points,col in sorted(polygons,key=lambda a:-a[0]):d.polygon(points,fill=col)
    for name,obj in state['missiles'].items():
        if not obj['alive']:continue
        xy,z=project(obj['p']);x,y=xy[0]
        if z[0]>.001 and 0<x<w*.76 and 96<y<h-35:
            color=(255,183,77) if obj['team']=='Red' else (123,244,222)
            d.ellipse((x-3,y-3,x+3,y+3),fill=color)
            tail=np.array(obj['p'])-np.array(obj['v'])*2
            line3([tail,obj['p']],color,2)
    for x,y,label,color,alive,warning in labels:
        if not alive:d.line((x-6,y-6,x+6,y+6),fill=color,width=2);d.line((x-6,y+6,x+6,y-6),fill=color,width=2)
        else:d.ellipse((x-2,y-2,x+2,y+2),fill=color)
        d.text((x+7,y+5),label,font=FONT(14),fill=color)
        if warning:d.ellipse((x-12,y-12,x+12,y+12),outline=(255,211,98),width=2)
    d.rectangle((0,0,w,91),fill=(8,15,27));d.rectangle((int(w*.76),92,w,h),fill=(8,16,29))
    name='今回のB42' if run['candidate']=='B42' else '維持しているL50'
    d.text((24,12),name+'  /  H4相手・赤陣営',font=FONT(27),fill=WHITE)
    d.text((24,49),f"seed {run['seed']}  |  実ログ3D再生  |  t={state['t']:.0f} / {run['duration']:.0f} 秒",font=FONT(18),fill=MUTED)
    titles={'overview':'全域を斜めから','top':'真上から','side':'F4 側方・実寸','chase':'F4 後方・実寸','front':'F4 正面・実寸','escort':'自軍護衛機の周囲'}
    x=int(w*.76)+18;y=111
    for text,col in [(titles[mode],WHITE),(f'機体表示 ×{scale}',MUTED),('機体外観: 参考モデル',MUTED),('バンク角: 軌跡から推定',MUTED)]:
        d.text((x,y),text,font=FONT(18),fill=col);y+=29
    y+=14
    for team,color in [('Red',RED),('Blue',BLUE)]:
        fs=[a for n,a in state['fighters'].items() if a['team']==team and not n.endswith('E')]
        escort=state['fighters'][team+'/'+team+'E']
        d.text((x,y),('自軍' if team=='Red' else 'H4')+f"  戦闘機 {sum(a['alive'] for a in fs)}/4",font=FONT(18),fill=color);y+=28
        d.text((x,y),'護衛機 '+('生存' if escort['alive'] else '喪失')+f" / 残弾 {sum(a['ammo'] for a in fs if a['alive'])}",font=FONT(16),fill=MUTED);y+=32
    own=state['fighters']['Red/RedE'];fs=[a for n,a in state['fighters'].items() if n.startswith('Red/') and not n.endswith('E') and a['alive']]
    gap=min((np.linalg.norm(np.array(a['p'])-own['p']) for a in fs),default=0)
    y+=8;d.text((x,y),f'護衛まで最寄り {gap:.1f} km',font=FONT(16),fill=WHITE);y+=34
    d.text((x,y),'最近のイベント',font=FONT(18),fill=WHITE);y+=32
    for e in [e for e in run['events'] if e['t']<=state['t']][-4:]:
        d.text((x,y),f"{e['t']:.0f}s {e['text']}",font=FONT(14),fill=RED if e['asset'].startswith('Red/') else BLUE);y+=27
    if t>=run['duration']:
        d.text((x,h-110),('勝利' if run['outcome']=='win' else '敗北')+f"  score {run['score']:.5f}",font=FONT(23),fill=WHITE)
    d.rectangle((0,h-33,int(w*.76),h),fill=(8,15,27))
    d.text((20,h-27),'赤=自軍  青=H4  円=被弾警報  ×=喪失  /  一試合の診断例・性能は平均とSEで判断',font=FONT(14),fill=MUTED)
    return im


FONT_CACHE={}
def FONT(size):
    if size not in FONT_CACHE:FONT_CACHE[size]=ImageFont.truetype(JP_FONT,size)
    return FONT_CACHE[size]


MESHES={'fighter':aircraft_mesh(), 'escort':aircraft_mesh(True)}


def export_video(run,out,fps,speed):
    seconds=run['duration']/speed+3;count=math.ceil(seconds*fps)
    writer=cv2.VideoWriter(str(out),cv2.VideoWriter_fourcc(*'avc1'),fps,(1280,720))
    assert writer.isOpened(),'H264エンコーダーを開けない'
    modes=['overview','top','side','chase','escort','front']
    try:
        for index in range(count):
            t=min(index/fps*speed,run['duration']);fraction=t/run['duration']
            segment=min(5,int(fraction*6));phase=(fraction*6)%1
            im=render_scene(run,t,modes[segment],phase)
            writer.write(cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR))
            if index%(fps*10)==0:print(run['candidate'],index,'/',count,flush=True)
        for t in [0,run['duration']*.5,run['duration']]:
            mode='overview' if t==0 or t==run['duration'] else 'chase'
            render_scene(run,t,mode,.12).save(out.with_name(run['candidate'].lower()+f'_preview_{int(t):04d}.png'))
    finally:writer.release()
    capture=cv2.VideoCapture(str(out));actual=int(capture.get(cv2.CAP_PROP_FRAME_COUNT));actual_fps=capture.get(cv2.CAP_PROP_FPS)
    assert actual==count and abs(actual_fps-fps)<1e-6,(actual,count,actual_fps)
    for frame in [0,count//2,count-1]:
        capture.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,image=capture.read()
        assert ok and image.shape[:2]==(720,1280),frame
    capture.release()
    return dict(file=out.name,sha256=sha(out),bytes=out.stat().st_size,codec='H264/avc1',
                width=1280,height=720,fps=fps,frames=count,seconds=count/fps,simulation_speed=speed)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--seed',type=int,default=26093027)
    parser.add_argument('--fps',type=int,default=20);parser.add_argument('--speed',type=float,default=24)
    parser.add_argument('--html-only',action='store_true');args=parser.parse_args()
    runs=[compact_run(w,args.seed,'Red') for w in ['B42','L50']]
    assert runs[0]['initial_state_sha256']==runs[1]['initial_state_sha256']
    out=HERE/'media';out.mkdir(exist_ok=True)
    payload=dict(runs=runs,meshes=MESHES,limitations=['位置・速度・生死・残弾・MWS・ミサイルは実ログ。記録間隔3秒の間は線形補間。',
        '架空の汎用ジェット外観。実機型式/機体寸法/外装と実際のバンク角は記録されていない。',
        'バンク角は速度と旋回率から推定（表示用に±60度）。方策/物理演算に使わない。',
        '全域表示は機体を拡大。追従近接ビューは表示×1が実寸参考モデル。',
        '真値の俯瞰表示はAgentが見た情報とは異なる。喪失をミサイル命中と断定しない。'])
    html=(HERE/'template.html').read_text().replace('__PAYLOAD__',json.dumps(payload,ensure_ascii=False,separators=(',',':')))
    html=html.replace('__VIEWER_JS__',(HERE/'viewer.js').read_text())
    (HERE/'comparison.html').write_text(html)
    video=read(HERE/'manifest.json').get('videos',[]) if args.html_only and (HERE/'manifest.json').exists() else []
    if not args.html_only:
        for run in runs:video.append(export_video(run,out/(run['candidate'].lower()+'_multiview.mp4'),args.fps,args.speed))
    tactical={}
    for run in runs:
        own=[e for e in run['events'] if e['kind']=='launch' and e['asset'].startswith(run['color']+'/')]
        assert len(own)==run['own_missiles_fired']
        attack=next(e for e in run['events'] if e['kind']=='launch' and e['target']=='Red/RedE')
        frame=next(f for f in run['frames'] if f['t']==attack['observed_t'])
        escort=frame['fighters']['Red/RedE']
        closest=min(math.dist(a['p'],escort['p']) for n,a in frame['fighters'].items()
                    if n.startswith('Red/') and not n.endswith('E') and a['alive'])
        tactical[run['candidate']]=dict(score=run['score'],outcome=run['outcome'],end_seconds=run['duration'],
            own_missiles_fired=run['own_missiles_fired'],own_fighters_alive=run['own_fighters_alive'],own_escort_alive=run['own_escort_alive'],
            first_own_shot=own[0],own_shots_at_enemy_escort=[e for e in own if e['target']=='Blue/BlueE'],
            enemy_first_shot_at_own_escort=attack,nearest_own_to_escort_at_first_attack_km=closest,
            losses=[e for e in run['events'] if e['kind']=='loss'],own_shots=own)
    (HERE/'tactical_metrics.json').write_text(json.dumps(tactical,ensure_ascii=False,indent=2)+'\n')
    audit=dict(status='visualization_created',selection='最新第4回/seed26093027/赤/H4。勝敗が分かれる診断例として選択。平均成績を代表する標本ではない。',
        strongest_interpretation='最高性能が確定した意味ではなく、独立追試を経て維持している固定L50を比較対象にした。',
        source_runs=[{k:v for k,v in run.items() if k not in ('frames','events')} for run in runs],
        events={run['candidate']:run['events'] for run in runs},videos=video,
        html=dict(file='comparison.html',sha256=sha(HERE/'comparison.html'),bytes=(HERE/'comparison.html').stat().st_size),
        code_sha256={name:sha(HERE/name) for name in ['render.py','viewer.js','template.html','verify_viewer.cjs']},
        libraries=dict(opencv=cv2.__version__,numpy=np.__version__),limitations=payload['limitations'],
        simulator_rerun=False,performance_results_changed=False)
    (HERE/'manifest.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
    print('saved',HERE/'comparison.html',flush=True)


if __name__=='__main__':main()
