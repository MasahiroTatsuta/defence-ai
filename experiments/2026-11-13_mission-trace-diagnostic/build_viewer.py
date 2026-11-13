#!/usr/bin/env python3
"""全160戦・両視点の3秒刻みを一つのオフラインHTMLへ。外部依存なし。"""
import base64
import gzip
import hashlib
import json
import lzma
from pathlib import Path

HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def km(p):return [round(x/1000,2) for x in p] if p else None


def main():
    if (HERE/'completion.json').exists():raise SystemExit('completed phase is immutable')
    data={}
    summaries={(r['card_id'],r['module']):r for r in read(HERE/'case_team_summary.json')}
    with lzma.open(HERE/'all_team_frames.jsonl.xz','rt') as f:
        for line in f:
            r=json.loads(line);key=r['card_id']+'|'+r['module']
            if key not in data:
                s=summaries[r['card_id'],r['module']]
                data[key]=dict(summary={k:s[k] for k in ('opponent','variant','seed','color','module','result','score','duration_s','aggregate_launched_missiles','hits','terminal_alive')},frames=[])
            # coordinates rounded to 10m for display only; complete numerical tables remain in XZ.
            data[key]['frames'].append([r['t'],km(r['escort_pos']),
                [[int(x['id'].split(':')[0].split('_')[-1]),*km(x['p']),x['a'],x['s'],x['f'],x['m']] for x in r['fighters']],
                [km(p) for p in r['observed_enemies']],round(r['nearest_fighter_m']/1000,2) if r['nearest_fighter_m'] is not None else None,
                round(r['nearest_observed_enemy_m']/1000,2) if r['nearest_observed_enemy_m'] is not None else None,
                r['requests'],r['filtered_commands'],r['ammo_decrements'],r['recorded_ammo']])
    assert len(data)==320
    payload=json.dumps(data,separators=(',',':'),allow_nan=False).encode();packed=gzip.compress(payload,mtime=0)
    template=(HERE/'viewer_template.html').read_text();assert template.count('__PAYLOAD__')==1
    html=template.replace('__PAYLOAD__',base64.b64encode(packed).decode())
    (HERE/'mission_viewer.html').write_text(html)
    proof=dict(cases=160,team_views=320,frames=sum(len(v['frames']) for v in data.values()),
        time_decimation=False,display_position_rounding_m=10,network_requests=0,
        uncompressed_payload_sha256=hashlib.sha256(payload).hexdigest(),gzip_sha256=hashlib.sha256(packed).hexdigest(),
        html_sha256=hashlib.sha256(html.encode()).hexdigest(),html_bytes=len(html.encode()))
    (HERE/'viewer_build.json').write_text(json.dumps(proof,indent=2)+'\n');print(proof)


if __name__=='__main__':main()
