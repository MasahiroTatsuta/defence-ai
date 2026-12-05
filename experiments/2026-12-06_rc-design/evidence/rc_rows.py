"""L2の実記録に RC（target が相手護衛と識別できない航跡で高度8,000m未満なら、射撃閾値の番号を3〈.3〉以下に）を当てはめたときの、当たる行・発射の行の数（診断のみ）。
使い方（リポジトリの experiments/ で）：python3 -B 2026-12-06_rc-design/evidence/rc_rows.py 2026-12-05_ev1-exploration L2 → 出力は rc_rows_evl_L2.out。"""
import json,lzma,glob,sys,collections,statistics as st
from pathlib import Path
sys.path.insert(0,'2026-12-06_pd-exploration/helpers')
from s1_reference import is_escort_track
run=sys.argv[1];arm=sys.argv[2]
cnt=collections.defaultdict(list)
for f in sorted(glob.glob(run+'/accepted/*.json')):
    root=Path(json.load(open(f))['output_root'])/'matches'
    for m in sorted(root.iterdir()):
        c=json.load(open(m/'card.json'))
        if c['block']!='G' or c['variant']!=arm:continue
        ap=lf=lf_any=rows=0
        for l in lzma.open(m/'s1_legal.jsonl.xz'):
            r=json.loads(l)
            if r.get('kind')!='deploy':continue
            rows+=1;a=r['applied_action'];tg=int(a['target']);en=r['input']['enemies']
            if r['launch_flag']:lf_any+=1
            if tg<1 or tg>len(en):continue
            p,v=en[tg-1]
            if is_escort_track(p,v) or -p[2]>=8000:continue
            if int(a['shotThreshold'])>3:
                ap+=1
                if r['launch_flag']:lf+=1
        cnt[c['opponent']].append((ap,lf,lf_any,rows))
for o,xs in sorted(cnt.items()):
    print(o,'matches',len(xs),'RC rows/match',round(st.mean(x[0] for x in xs),1),'launch rows among them/match',round(st.mean(x[1] for x in xs),2),
          'all launch rows/match',round(st.mean(x[2] for x in xs),2),'deploy rows/match',round(st.mean(x[3] for x in xs)))
