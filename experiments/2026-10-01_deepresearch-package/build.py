"""保存済み競技ログだけで調査資料を作る。ASRC/Ray/学習を起動しない。"""
import argparse
import bisect
import collections
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import shutil

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FRESH = ROOT / 'experiments/2026-09-30_b42-l50-fresh'
OUT = ROOT / 'results/deepresearch_20261001'
FONT = '/Library/Fonts/Arial Unicode.ttf'
FONTS = {s: ImageFont.truetype(FONT, s) for s in (15, 17, 19, 22, 25, 29)}
COLORS = {'Red': (255, 128, 139), 'Blue': (103, 195, 255)}
BG = (13, 24, 40)
FG = (231, 239, 248)
DIM = (150, 173, 195)
# 結果を見た後の層別選択。性能測定に使わない。
CASES = [
    ('C01', 26093027, 'Red', 'H4', '既存の成功例と敗戦：L50勝/B42負'),
    ('C02', 26093025, 'Red', 'H4', '逆転例：L50負/B42勝'),
    ('C03', 26093026, 'Red', 'H4', '両候補の勝利'),
    ('C04', 26093026, 'Blue', 'H4', '両候補の敗戦・陣営反転'),
    ('C05', 26093025, 'Blue', 'H4', 'L50負/B42分：決着しない原因'),
    ('C06', 26093029, 'Blue', 'H4', '両候補の勝利・陣営反転'),
    ('C07', 26093025, 'Red', 'BenchMark', '相手変更：第4回先頭seed/赤'),
    ('C08', 26093025, 'Blue', 'BenchMark', '相手変更：同seed/青'),
]


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_json(p, v):
    Path(p).write_text(json.dumps(v, ensure_ascii=False, indent=2) + '\n')


def write_csv(p, rows):
    assert rows
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with Path(p).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
                             for k, v in r.items()})


def gate_reason(a):
    g = a['gates']
    if not g['target_requested']:
        return 'no_observed_track' if not a['observation']['enemy_tracks'] else 'no_target_selected'
    for key in ('track_available', 'launchable', 'simultaneous_ok', 'range_ok', 'interval_ok'):
        if g.get(key) is False:
            return key + '_blocked'
    assert g['fire_accepted']
    return 'fire_command_accepted'


def load(row, folder, case):
    for name, digest in row['provenance']['files_sha256'].items():
        assert sha(folder / name) == digest, (folder, name)
    frames, launches, losses, seen = [], [], [], set()
    with gzip.open(folder / 'trace.jsonl.gz', 'rt') as f:
        for line in f:
            s = json.loads(line)['state']
            fighters = {}
            for name, a in s['fighters'].items():
                fighters[name] = dict(p=[a['pos'][0]/1000, a['pos'][1]/1000, -a['pos'][2]/1000],
                    v=[a['vel'][0]/1000, a['vel'][1]/1000, -a['vel'][2]/1000],
                    alive=a['alive'], team=a['team'], ammo=a['remaining_missiles'],
                    warning=bool((a.get('mws') or {}).get('track')))
                if frames and frames[-1]['fighters'][name]['alive'] and not a['alive']:
                    losses.append(dict(time_s=s['time'], kind='asset_loss_observed', asset=name))
            missiles = {}
            for name, a in s['missiles'].items():
                missiles[name] = dict(p=[a['pos'][0]/1000, a['pos'][1]/1000, -a['pos'][2]/1000],
                    v=[a['vel'][0]/1000, a['vel'][1]/1000, -a['vel'][2]/1000],
                    alive=a['alive'], team=a['team'], target=(a.get('target') or {}).get('truth'),
                    launch=a['launched_time']['value'], mode=a['mode'])
                if name not in seen:
                    parent=name.rsplit('/', 1)[0]; target=missiles[name]['target']
                    e=dict(time_s=a['launched_time']['value'], observed_time_s=s['time'],
                        kind='missile_launch', asset=parent, missile=name, target=target)
                    if parent in fighters and target in fighters:
                        e.update(range_at_first_observation_km=math.dist(fighters[parent]['p'], fighters[target]['p']),
                            altitude_advantage_at_first_observation_km=fighters[parent]['p'][2]-fighters[target]['p'][2])
                    launches.append(e); seen.add(name)
            frames.append(dict(t=s['time'], fighters=fighters, missiles=missiles))
    assert len(frames)==row['trace']['frames']
    own=[e for e in launches if e['asset'].startswith(row['color']+'/')]
    assert len(own)==row['own_missiles_fired']
    decision_rows, groups, reasons = [], [], collections.Counter()
    with gzip.open(folder / 'decisions.jsonl.gz', 'rt') as f:
        for line in f:
            group=json.loads(line); groups.append(group)
            for agent, a in group['agents'].items():
                obs=a['observation']; g=a['gates']; reason=gate_reason(a); reasons[reason]+=1
                target=(a['selected_target'] or {}).get('truth')
                decision_rows.append(dict(time_s=group['time'], agent=agent, asset=obs['parent'],
                    observed_track_count=len(obs['enemy_tracks']),
                    observed_tracks=[dict(asset=t.get('truth'), observation_time=t.get('time'), pos_m_NED=t.get('pos'), vel_mps_NED=t.get('vel')) for t in obs['enemy_tracks']],
                    mws_count=obs['mws_count'], selected_target=target, **g, **a['gate_limits'],
                    blocked_reason=reason, not_evaluated_gates=a['not_evaluated_gates'],
                    action=a['applied_action'], action_mask=obs['action_mask']))
    assert sum(r['fire_accepted'] for r in decision_rows)==row['own_fire_commands']
    label=f'{case}_{row["candidate"]}'
    dest=OUT/'data'/label; dest.mkdir(parents=True, exist_ok=True)
    write_csv(dest/'decisions.csv', decision_rows)
    physical=[]
    for f in frames:
        for kind in ('fighters', 'missiles'):
            for name,a in f[kind].items():
                physical.append(dict(time_s=f['t'], kind=kind, asset=name, team=a['team'], alive=a['alive'],
                    x_km=a['p'][0], y_km=a['p'][1], altitude_km=a['p'][2],
                    vx_kmps=a['v'][0], vy_kmps=a['v'][1], climb_kmps=a['v'][2],
                    ammo=a.get('ammo'), mws_warning=a.get('warning'), target=a.get('target'),
                    launch_time_s=a.get('launch'), missile_mode=a.get('mode')))
    write_csv(dest/'trajectories.csv', physical)
    write_csv(dest/'events.csv', sorted(launches+losses, key=lambda e:e['time_s']))
    per_asset=[]
    for name,a in frames[0]['fighters'].items():
        if not name.startswith(row['color']+'/') or name.endswith('E'): continue
        shots=[e for e in own if e['asset']==name]; last=frames[-1]['fighters'][name]
        records=[d for d in decision_rows if d['asset']==name]
        per_asset.append(dict(asset=name, initial_ammo=a['ammo'], actual_launches=len(shots),
            enemy_escort_launches=sum(str(e['target']).endswith('E') for e in shots),
            first_launch_s=min((e['time_s'] for e in shots),default=None),
            last_launch_s=max((e['time_s'] for e in shots),default=None),
            terminal_alive=last['alive'], terminal_ammo=last['ammo'],
            decision_count=len(records), gate_reason_counts=dict(collections.Counter(d['blocked_reason'] for d in records))))
    meta=dict(case=case, candidate=row['candidate'], seed=row['seed'], color=row['color'], opponent=row['opponent'],
        score=row['score'], outcome=row['outcome'], duration_s=frames[-1]['t'],
        weight_sha256=row['weight_sha256'], run_id=row['provenance']['run_id'],
        source_directory=str(folder.relative_to(ROOT)), initial_state_sha256=row['trace']['initial_state_sha256'],
        source_files_sha256=row['provenance']['files_sha256'],
        actual_launches=len(own), accepted_fire_commands=row['own_fire_commands'],
        shots_per_sim_minute=len(own)/(frames[-1]['t']/60),
        enemy_escort_launches=sum(str(e['target']).endswith('E') for e in own),
        own_escort_alive=row['own_escort_alive'], own_fighters_alive=row['own_fighters_alive'],
        gate_reason_counts=dict(reasons), per_asset=per_asset)
    write_json(dest/'summary.json', meta)
    return dict(meta=meta, frames=frames, times=[f['t'] for f in frames], groups=groups,
                group_times=[g['time'] for g in groups], launches=launches, losses=losses)


def state_at(run,t):
    t=min(t,run['meta']['duration_s'])
    i=max(0,bisect.bisect_right(run['times'],t)-1)
    return run['frames'][i], i


def plot(d,run,t,box,axes='xy',zoom=False):
    x,y,w,h=box; margin=35; f,index=state_at(run,t)
    own=run['meta']['color']; escort=f['fighters'][own+'/'+own+'E']
    if zoom:
        cx,cy=escort['p'][:2]; bounds=(cx-60,cx+60,cy-60,cy+60)
        title='自軍E中心 ±60km / 上空'
    elif axes=='yz':
        bounds=(-160,160,0,22); title='側面 y / 高度 km（xは投影で省略）'
    else:
        bounds=(-160,160,-160,160); title='固定上空 x / y km（全陣営の真値）'
    d.rounded_rectangle((x,y,x+w,y+h),radius=8,fill=(20,36,55),outline=(58,79,98))
    d.text((x+12,y+8),title,font=FONTS[17],fill=FG)
    lo,hi,bot,top=bounds; left=x+margin; right=x+w-15; ytop=y+38; ybot=y+h-30
    # 上空は縦横とも同じkm/px。側面は高低差を読めるよう非等方、明示する。
    if axes=='xy':
        unit=min((right-left)/(hi-lo),(ybot-ytop)/(top-bot))
        midx=(left+right)/2; midy=(ytop+ybot)/2
        left=midx-unit*(hi-lo)/2; right=midx+unit*(hi-lo)/2
        ytop=midy-unit*(top-bot)/2; ybot=midy+unit*(top-bot)/2
    def project(p):
        a,b=(p[1],p[2]) if axes=='yz' else p[:2]
        return left+(a-lo)/(hi-lo)*(right-left), ybot-(b-bot)/(top-bot)*(ybot-ytop)
    def inside(p):
        px,py=project(p); return left<=px<=right and ytop<=py<=ybot
    ticks=range(math.ceil(lo/40)*40,math.floor(hi/40)*40+1,40)
    for val in ticks:
        px=left+(val-lo)/(hi-lo)*(right-left)
        d.line((px,ytop,px,ybot),fill=(37,57,75));d.text((px-12,ybot+4),str(val),font=FONTS[15],fill=DIM)
    yticks=range(0,23,5) if axes=='yz' else range(math.ceil(bot/40)*40,math.floor(top/40)*40+1,40)
    for val in yticks:
        py=ybot-(val-bot)/(top-bot)*(ybot-ytop)
        d.line((left,py,right,py),fill=(37,57,75));d.text((x+3,py-7),str(val),font=FONTS[15],fill=DIM)
    for name,a in f['fighters'].items():
        col=COLORS[a['team']]
        trail=[project(ff['fighters'][name]['p']) for ff in run['frames'][max(0,index-40):index+1]
               if ff['fighters'][name]['alive'] and inside(ff['fighters'][name]['p'])]
        if len(trail)>1:d.line(trail,fill=tuple(int(c*.48) for c in col),width=2)
        if not inside(a['p']):continue
        px,py=project(a['p']);short=name.split('/')[-1];r=7 if short.endswith('E') else 4
        if a['alive']:
            d.ellipse((px-r,py-r,px+r,py+r),fill=col)
            if a['warning']:d.ellipse((px-10,py-10,px+10,py+10),outline=(255,203,89),width=2)
            end=project([a['p'][j]+a['v'][j]*18 for j in range(3)])
            if left<=end[0]<=right and ytop<=end[1]<=ybot:d.line((px,py,*end),fill=col,width=2)
        else:
            d.line((px-5,py-5,px+5,py+5),fill=col,width=2);d.line((px-5,py+5,px+5,py-5),fill=col,width=2)
        d.text((px+7,py-10),short,font=FONTS[15],fill=col)
    for name,a in f['missiles'].items():
        if a['alive'] and inside(a['p']):
            px,py=project(a['p']);col=COLORS[a['team']]
            d.rectangle((px-2,py-2,px+2,py+2),fill=(255,226,132))
            target=a['target']
            if target in f['fighters'] and inside(f['fighters'][target]['p']):
                tx,ty=project(f['fighters'][target]['p']);d.line((px,py,tx,ty),fill=tuple(int(c*.5) for c in col))
    if axes=='yz':d.text((x+w-210,y+8),'縦横倍率は異なる',font=FONTS[15],fill=(255,210,118))


def panel(run,t):
    im=Image.new('RGB',(960,990),BG);d=ImageDraw.Draw(im);meta=run['meta']
    actual=min(t,meta['duration_s']);f,i=state_at(run,t)
    ended=t>meta['duration_s']; own=meta['color']
    d.text((18,8),f'{meta["case"]} {meta["candidate"]} 自軍={own} vs {meta["opponent"]}',font=FONTS[25],fill=FG)
    d.text((18,41),f't={actual:.1f}s / {meta["duration_s"]:.0f}s'+('  終了・最終状態を保持' if ended else ''),font=FONTS[19],fill=DIM)
    plot(d,run,t,(15,75,490,480));plot(d,run,t,(515,75,430,430),zoom=True)
    plot(d,run,t,(15,570,930,170),axes='yz')
    ownshots=[e for e in run['launches'] if e['asset'].startswith(own+'/') and e['time_s']<=actual]
    foes=[e for e in run['launches'] if not e['asset'].startswith(own+'/') and e['time_s']<=actual]
    d.text((525,515),f'累積実発射 自軍{len(ownshots)} / 敵{len(foes)}',font=FONTS[19],fill=(255,219,131))
    group=None
    if run['groups']:
        gi=max(0,bisect.bisect_right(run['group_times'],actual)-1);group=run['groups'][gi]
    records={a['observation']['parent']:a for a in group['agents'].values()} if group else {}
    d.text((18,752),'自軍 / 残弾 / 実発射 / 最新の判断（記録時刻に注意）',font=FONTS[19],fill=FG)
    for j,n in enumerate([own+'/'+own+f'F{k}' for k in range(1,5)]):
        a=f['fighters'][n];rec=records.get(n);shots=sum(e['asset']==n for e in ownshots)
        reason=gate_reason(rec) if rec and a['alive'] else '機体喪失'
        # 末尾では最後の行動ログを保持するが、読者が現在の判断と混同しないよう時刻を出す。
        label=f'{n.split("/")[-1]}  残{a["ammo"]}  発射{shots}  {"警報" if a["warning"] else "警報なし"}  '
        if rec:label+=f'{reason} @{rec["time"]:.0f}s'
        else:label+=reason
        d.text((18,785+j*25),label,font=FONTS[17],fill=COLORS[own] if a['alive'] else DIM)
    latest=sorted([e for e in run['launches'] if e['time_s']<=actual],key=lambda e:e['time_s'])[-2:]
    for j,e in enumerate(latest):
        text=f'直近発射 {e["time_s"]:.0f}s {e["asset"].split("/")[-1]} → {str(e["target"]).split("/")[-1]}'
        d.text((18,892+j*25),text,font=FONTS[17],fill=(255,218,132))
    d.text((18,949),'点=機体  ×=喪失  黄枠=MWS  黄点=ミサイル  軌跡=直近120秒',font=FONTS[15],fill=DIM)
    d.text((18,970),'3秒ログの直前状態。真値と観測は別。発射先の線は命中の証拠ではない。',font=FONTS[15],fill=DIM)
    return im


def pair_image(a,b,t,subtitle):
    im=Image.new('RGB',(1920,1080),BG);d=ImageDraw.Draw(im)
    d.text((18,8),subtitle,font=FONTS[29],fill=FG)
    d.text((18,45),'同一seed/初期状態の比較 | 左=L50 右=B42 | 実時間同期（短い試合は終了後に保持）',font=FONTS[19],fill=DIM)
    im.paste(panel(a,t),(0,90));im.paste(panel(b,t),(960,90));return im


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--no-video',action='store_true');args=parser.parse_args()
    for folder in ('data','videos','images','context','prompts','reference_3d'):
        (OUT/folder).mkdir(parents=True,exist_ok=True)
    rows=[]
    for p in sorted((FRESH/'recovered').glob('*/summary.json')):
        for row in read(p)['matches']:
            if row['phase']=='evaluation': rows.append((row,p.parent/row['directory']))
    assert len(rows)==160
    write_csv(OUT/'data/all_160_results.csv', [dict(candidate=r['candidate'],seed=r['seed'],color=r['color'],
        opponent=r['opponent'],score=r['score'],outcome=r['outcome'],actual_launches=r['own_missiles_fired'],
        accepted_fire_commands=r['own_fire_commands'],terminal_ammo_alive=r['own_remaining_missiles_alive'],
        own_escort_alive=r['own_escort_alive'],own_fighters_alive=r['own_fighters_alive'],
        run_id=r['provenance']['run_id']) for r,_ in rows])
    aggregate=[]
    for candidate in ('L50','B42'):
        for opponent in ('H4','BenchMark'):
            group=[r for r,_ in rows if r['candidate']==candidate and r['opponent']==opponent]
            aggregate.append(dict(candidate=candidate,opponent=opponent,n=len(group),
                mean_launches=sum(r['own_missiles_fired'] for r in group)/len(group),
                min_launches=min(r['own_missiles_fired'] for r in group),max_launches=max(r['own_missiles_fired'] for r in group),
                zero_launch_matches=sum(r['own_missiles_fired']==0 for r in group)))
    write_json(OUT/'data/all_160_launch_summary.json',aggregate)
    index=[];case_reports=[];videos=[];windows=[]
    for cid,seed,color,opponent,purpose in CASES:
        pair=[]
        for candidate in ('L50','B42'):
            row,folder=next((r,p) for r,p in rows if (r['candidate'],r['seed'],r['color'],r['opponent'])==(candidate,seed,color,opponent))
            run=load(row,folder,cid);pair.append(run);case_reports.append(run['meta'])
            index.append(dict(case=cid,purpose=purpose,**{k:run['meta'][k] for k in ('candidate','seed','color','opponent','score','outcome','duration_s','actual_launches','enemy_escort_launches')}))
        a,b=pair
        assert a['meta']['initial_state_sha256']==b['meta']['initial_state_sha256']
        duration=max(a['meta']['duration_s'],b['meta']['duration_s'])
        times=set([0,min(a['meta']['duration_s'],b['meta']['duration_s']),duration])
        for run in pair:
            own=[e for e in run['launches'] if e['asset'].startswith(color+'/')]
            escortshots=[e for e in run['launches'] if str(e['target']).endswith('E')]
            ownloss=[e for e in run['losses'] if e['asset'].startswith(color+'/')]
            for label,events in [('first_own_shot',own[:1]),('first_escort_targeted_shot',escortshots[:1]),('first_own_loss',ownloss[:1])]:
                for e in events:
                    center=e.get('observed_time_s',e['time_s']);times.add(center)
                    windows.append(dict(case=cid,candidate=run['meta']['candidate'],event=label,event_time_s=e['time_s'],
                        observed_time_s=center,start_s=max(0,center-60),end_s=min(run['meta']['duration_s'],center+60),
                        suggested_views='fixed_xy + y_altitude + escort_xy + decision_log'))
        selected=sorted(times)
        # 全時刻PNGは精読用、一覧は4枚で各試合の流れを比較。
        for t in selected:
            pair_image(a,b,t,f'{cid}: {purpose} | key t={t:.0f}s').save(OUT/'images'/f'{cid}_t{t:04.0f}.png')
        boardtimes=[selected[0],selected[len(selected)//3],selected[(len(selected)*2)//3],selected[-1]]
        board=Image.new('RGB',(1920,1080),BG)
        for j,t in enumerate(boardtimes):
            board.paste(pair_image(a,b,t,f'{cid}: {purpose} | t={t:.0f}s').resize((960,540)),((j%2)*960,(j//2)*540))
        board.save(OUT/'images'/f'{cid}_contact_sheet.png')
        if not args.no_video:
            fps=10;speed=24;path=OUT/'videos'/f'{cid}_paired_fixed_views.mp4'
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'avc1'),fps,(1920,1080));assert writer.isOpened()
            count=math.ceil(duration/speed*fps)+fps
            for i in range(count):
                t=min(duration,i*speed/fps)
                im=pair_image(a,b,t,f'{cid}: {purpose} | 24x / 10fps')
                writer.write(cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR))
            writer.release()
            cap=cv2.VideoCapture(str(path));assert cap.isOpened()
            n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));assert n==count
            for position in (0,n//2,n-1):
                cap.set(cv2.CAP_PROP_POS_FRAMES,position);ok,frame=cap.read();assert ok and frame.shape[:2]==(1080,1920)
            codec=int(cap.get(cv2.CAP_PROP_FOURCC));cap.release()
            videos.append(dict(file=str(path.relative_to(OUT)),frames=n,fps=fps,speed=speed,
                seconds=n/fps,fourcc=''.join(chr((codec>>(8*j))&255) for j in range(4)),bytes=path.stat().st_size))
        print(cid, 'generated', len(selected), 'keyframes', 'video' if not args.no_video else '', flush=True)
    write_csv(OUT/'data/case_index.csv',index)
    write_csv(OUT/'data/recommended_event_windows.csv',windows)
    write_json(OUT/'data/selected_16_diagnostics.json',case_reports)
    write_json(HERE/'video_verification.json',videos)
    shutil.copy2(FRESH/'final_analysis.json',OUT/'context/formal_160_statistics.json')
    # 信頼する文書を明示的に限定してコピー。認証・環境・重み・API応答を収集しない。
    for source,target in [(FRESH/'final_result.md','formal_160_result.md'),
        (ROOT/'experiments/2026-09-27_shot-threshold/complete_result.md','previous_shot_threshold_result.md')]:
        shutil.copy2(source,OUT/'context'/target)
    run=FRESH/'recovered'/read(FRESH/'part4_recovery_report.json')['run_id']
    agent=run/'payload/eval/SubmissionAgent'
    verified_row=next(r for r,_ in rows if r['candidate']=='L50' and r['seed']==26093027 and r['color']=='Red' and r['opponent']=='H4')
    for name in ('agent_config.json','args.json','R8ContestPyAgentSample01.py'):
        assert sha(agent/name)==verified_row['provenance']['agent_files'][name]
        shutil.copy2(agent/name,OUT/'context'/name)
    folder=run/verified_row['directory']
    config=read(folder/'initial_config.json')
    ruler=config['manager']['Ruler']
    write_json(OUT/'context/actual_match_rulers.json',dict(selected_ruler=ruler,model=config['factory']['Ruler'][ruler]))
    write_json(OUT/'context/actual_evaluated_agent_config.json',config['factory']['Agent']['Agent_0'])
    source=run/'payload/eval/src/fight.py'
    assert sha(source)==read(run/'bundle_manifest.json')['files']['payload/eval/src/fight.py']
    shutil.copy2(source,OUT/'context/evaluated_fight.py')
    previous=ROOT/'experiments/2026-10-01_combat-visualization'
    for name in ('comparison.html',):shutil.copy2(previous/name,OUT/'reference_3d'/name)
    (OUT/'reference_3d/media').mkdir(exist_ok=True)
    for name in ('l50_multiview.mp4','b42_multiview.mp4'):
        shutil.copy2(previous/'media'/name,OUT/'reference_3d/media'/name)
    print('Data and media complete:',OUT,flush=True)


if __name__=='__main__':main()
