"""背景診断（新対戦0）：v1.1.0の固定R0/C0 840戦（experiments/2026-10-21_r0-extra-rest、全回収・独立検査済み）の
真値イベント（Shot/Hit）と真値trace から、自軍のミサイル1発ごとの結果と発射時の幾何を出す。
真値は答え合わせ専用で、提出Agentの判断には使わない。v1.1.0の標本なので新版の性能標本には数えない。
出力：diag/missiles_v110.json.gz（全発射）。集計は salvo_summary.py。"""
import gzip,json,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
STUDY=ROOT/'experiments/2026-10-21_r0-extra-rest'


def tval(t):return t['value'] if isinstance(t,dict) else t


def main():
    camp=json.loads((STUDY/'campaign.json').read_text());state=json.loads((STUDY/'state.json').read_text())
    assert json.loads((STUDY/'completion.json').read_text())['status']=='full_840_api_all_raw_and_independent_audit_passed'
    out=[];matches=[]
    for job in camp['jobs']:
        att=STUDY/state['jobs'][job['id']]['accepted_attempt']
        native=next((att/'job01/recovered/files').iterdir())
        for block in job['blocks']:
            for c in block:
                m=native/'run/matches'/c['card_id']
                v=json.loads((m/'0/validation_results.json').read_text());d,=v['details'].values()
                ids=json.loads((m/'track_ids_final.json').read_text());roles=json.loads((m/'truth_roles.json').read_text())
                ev=[json.loads(l) for l in gzip.decompress((m/'truth_events.jsonl.gz').read_bytes()).splitlines()]
                tr=[json.loads(l) for l in gzip.decompress((m/'trace.jsonl.gz').read_bytes()).splitlines()]
                snaps=[(tval(r['state']['time']),r['state']) for r in tr if 'state' in r and 'time' in r['state']]
                own=c['color']
                hits={}
                for e in ev:
                    if e['kind']=='Hit':hits.setdefault(e['missile'],[]).append(e)
                deaths={}
                for e in ev:
                    if e['kind'] in ('Hit','Crash'):
                        deaths.setdefault(e.get('target') if e['kind']=='Hit' else e.get('asset'),e['time'])
                last=snaps[-1][1] if snaps else {}
                alive_end={k for k,mm in last.get('missiles',{}).items() if mm.get('alive')}
                matches.append(dict(card=c['card_id'],variant=c['variant'],opp=c['opponent'],color=own,score=d['scores'][own],win=v['win']))
                for e in ev:
                    if e['kind']!='Shot':continue
                    tgt=ids.get(e['target'],e['target']);t=e['time'];snap=None
                    for st,s in snaps:
                        if st<=t+1e-9:snap=s
                        else:break
                    geo={}
                    if snap and tgt in snap['fighters'] and e['shooter'] in snap['fighters']:
                        a=snap['fighters'][e['shooter']];b=snap['fighters'][tgt]
                        dp=[b['pos'][i]-a['pos'][i] for i in range(3)];rng=math.sqrt(sum(x*x for x in dp))
                        ts=[-x for x in dp];vb=b['vel'];nb=math.sqrt(sum(x*x for x in vb)) or 1.
                        cosasp=sum(ts[i]*vb[i] for i in range(3))/(rng*nb) if rng>0 else 1.
                        inflight=[k for k,mm in snap.get('missiles',{}).items() if mm.get('alive') and mm.get('team')==e['team']
                                  and (mm.get('target') or {}).get('truth')==tgt and k!=e['missile']]
                        geo=dict(range=rng,shooter_alt=-a['pos'][2],target_alt=-b['pos'][2],aspect=math.degrees(math.acos(max(-1.,min(1.,cosasp)))),
                                 inflight_same_target=len(inflight),inflight_modes=[snap['missiles'][k].get('mode') for k in inflight],
                                 inflight_by_same_shooter=[k.startswith(e['shooter']+'/') for k in inflight])
                    h=hits.get(e['missile'],[]);hit_assets=[x['target'] for x in h];tdeath=deaths.get(tgt)
                    out.append(dict(card=c['card_id'],variant=c['variant'],opp=c['opponent'],own=(e['team']==own),shooter=e['shooter'],
                        role=roles.get(tgt,'unknown'),t=t,hit_target=tgt in hit_assets,
                        target_killed_by_other=(tdeath is not None and tdeath>=t and tgt not in hit_assets),
                        alive_at_end=e['missile'] in alive_end,**geo))
    (HERE/'missiles_v110.json.gz').write_bytes(gzip.compress(json.dumps(dict(missiles=out,matches=matches),separators=(',',':')).encode(),mtime=0))
    print('missiles',len(out),'matches',len(matches))


if __name__=='__main__':main()
