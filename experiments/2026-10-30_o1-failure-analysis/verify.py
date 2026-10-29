"""別経路で原票・主要集計を照合。解析モジュールをimportせずMLなし。"""
import gzip,hashlib,json,math,zipfile
from collections import Counter
from decimal import Decimal,localcontext
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
load=lambda p:json.loads(Path(p).read_text())
def close(a,b):assert math.isclose(float(a),float(b),rel_tol=1e-12,abs_tol=1e-12),(a,b)
def mean_se(values):
    with localcontext() as c:
        c.prec=50;n=Decimal(len(values));m=sum(values)/n
        variance=sum((x-m)**2 for x in values)/(n-1)
        return m,(variance/n).sqrt()
def main():
    pins={**load(HERE/'source_pins.json'),**load(HERE/'training_source_pins.json')}
    for name,expected in pins.items():
        if '!' in name:
            archive,entry=name.split('!',1)
            with zipfile.ZipFile(ROOT/archive) as z:data=z.read(entry)
        else:data=(ROOT/name).read_bytes()
        assert hashlib.sha256(data).hexdigest()==expected,name
    cases=load(HERE/'cases.json');summary=load(HERE/'summary.json');training=load(HERE/'training_summary.json')
    official=json.loads((ROOT/'experiments/2026-10-29_o1-raw-cpu-exploration/verified_rows_all.json').read_text(),parse_float=Decimal)
    lookup={(r['seed'],r['color'],r['variant']):r for r in official}
    seeds=sorted({r['seed'] for r in cases});assert len(seeds)==20 and len(cases)==len(official)==120
    for row in cases:
        r=lookup[row['seed'],row['color'],row['arm']];assert r['verified'] and r['error'] is None
        close(row['score'],r['score'])
    for key,value in summary['paired_differences'].items():
        contrast,color=key.split('/');a,b=contrast.split('-');colors=['Red','Blue'] if color=='paired_color_mean' else [color]
        xs=[sum(lookup[s,c,a]['score']-lookup[s,c,b]['score'] for c in colors)/Decimal(len(colors)) for s in seeds]
        mean,se=mean_se(xs);close(mean,value['mean']);close(se,value['se'])
    folders={}
    for name in pins:
        if name.endswith('/card.json'):
            p=ROOT/name;card=load(p);folders[card['card_id']]=p.parent
    assert len(folders)==120
    for row in cases:
        folder=folders[row['card_id']];ids=load(folder/'track_ids_final.json');roles=load(folder/'truth_roles.json')
        with gzip.open(folder/'truth_events.jsonl.gz','rt') as f:events=[json.loads(line) for line in f]
        own=[r for r in events if r['kind']=='Shot' and r['team']==row['color']]
        shots_at_enemy_escort=sum(ids.get(r['target'],r['target'])==row['enemy_escort'] for r in own)
        assert len(own)==row['own_shots'] and shots_at_enemy_escort==row['own_shots_at_enemy_escort']
        assert min(r['time'] for r in own)==row['first_own_shot']
        previous=None
        with gzip.open(folder/'trace.jsonl.gz','rt') as f:
            for line in f:
                state=json.loads(line)['state']
                if state['time']>120:break
                previous=state
        assert previous is not None and previous['time']==120
        escort=previous['fighters'][row['own_escort']];assert escort['alive'] and row['alive_at_120']
        ds=[sum((f['pos'][i]-escort['pos'][i])**2 for i in range(3))**.5/1000 for name,f in previous['fighters'].items() if f['alive'] and f['team']==row['color'] and roles[name]=='fighter']
        close(min(ds),row['nearest_escort_km_at_120'])
        rr=load(folder/'0/validation_results.json');assert ('win' if rr['win'] else 'loss' if rr['loss'] else 'draw')==row['result']
    for key,g in summary['groups'].items():
        a,c=key.split('/');rows=[r for r in cases if (r['arm'],r['color'])==(a,c)]
        assert len(rows)==20 and Counter(r['result'] for r in rows)==Counter(g['outcomes'])
        close(sum(r['first_own_shot'] for r in rows)/20,g['all_cases_first_own_shot']['mean'])
        close(sum(r['nearest_escort_km_at_120'] for r in rows)/20,g['all_cases_early_cover120']['mean'])
    assert training['shared_scenarios_and_initial_physics_checked']==130
    assert training['arms']['Ctrain']['opponent_color_counts']=={'H4/Blue':33,'H4/Red':33,'FrozenL50/Blue':33,'FrozenL50/Red':33}
    assert training['arms']['O1_raw']['opponent_color_counts']=={'H4/Blue':33,'H4/Red':33,'FrozenL50/Blue':32,'FrozenL50/Red':32}
    assert all(v['raw_utility_outside_unit_interval_episodes']==0 for v in training['arms'].values())
    result=dict(status='passed',independent_decimal_score_contrasts=9,independent_native_event_and_120second_geometry_cases=120,all_diagnostic_sources_rehashed=len(pins),training_originals=262,new_matches=0,new_gpu_seconds=0,policy_or_zip_changes=False,truth_diagnostic_only=True,scope='別経路の主要派生量検査。元の全stream中立性・CPU資源・native全更新検査は前工程の独立完了票を継承')
    (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
