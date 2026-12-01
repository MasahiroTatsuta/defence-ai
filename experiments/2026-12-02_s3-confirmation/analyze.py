"""S3 探索・独立追試の判定（experiments/2026-12-01_s3-design/design.md 5章、初回POST前に固定）。全jobの受理（全回収・Host独立検査合格）の後に実行する。
判定の計算は書き直さず、受理済みの試合を judge.py の記録形式へ並べて experiments/2026-12-01_s3-design/judge.py の
judge_stage(records, 段階, S3の高度保持の差し替え行/試合, その行のうち180秒以降の突破役の高度の中央値) を呼ぶだけ。
差し替え行と高度はHost検査（s3_verify）が全行再計算で数えた s3 の applied 行と、その行の記録した合法入力の自機の高度。
命中率は各試合の validation_results.json の diagnostics（公式得点と同じ「Hitイベント数÷全戦闘機の発射数」）から読む。
補助集計（design.md 5章）は判定に使わない。"""
import json,math,statistics as st,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from stage import PHASE,UNITS,PREVIOUS
sys.path.insert(0,str(ROOT/'experiments/2026-12-01_s3-design'))
import judge
JUDGE_SHA256='067d823c47b2bf656711a663bd9f88647f8862a8bd7d2466c006fde1a3001b97'  # 2026-12-01に固定したS3のjudge.py（初回POST前に照合）


def collect(plan,reports):
    """受理票の各カードを judge.py の記録へ。カード・検査票の不一致、欠損、重複は例外。"""
    out=[];seen=set();aux=[]
    for job in plan['jobs']:
        rep=reports[job['id']];assert rep['status']=='all_raw_independently_verified' and rep['verified_matches']==len(job['cards'])==len(rep['checks'])
        for card,check,probe in zip(job['cards'],rep['checks'],rep['probes']):
            assert check['status']=='passed' and check['card']==card and probe['status']=='passed' and probe['rules'] is not None
            assert card['card_id'] not in seen;seen.add(card['card_id'])
            d=read(Path(rep['output_root'])/'matches'/card['card_id']/'0/validation_results.json')['details']['0']
            g=d['diagnostics'];own=card['color'];opp='Blue' if own=='Red' else 'Red'
            assert check['scores']==d['scores']
            for side in (own,opp):  # 公式の命中率＝Hit数÷発射数（発射0なら0）を数え直して照合
                assert g['hit_rates'][side]==(g['hit_counts'][side]/g['launched_missiles'][side] if g['launched_missiles'][side]>0 else 0.0)
            out.append(dict(block=card['block'],unit=card['unit'],slot=card['slot'],seed=card['seed'],opponent=card['opponent'],color=own,variant=card['variant'],
                            score=check['scores'][own],hit_rate=g['hit_rates'][own],opponent_hit_rate=g['hit_rates'][opp]))
            aux.append(dict(card=card,score=check['scores'][own],win=check['scores'][own]>.5,draw=check['scores'][own]==.5,launched=g['launched_missiles'][own],hits=g['hit_counts'][own],
                            hit_rate=g['hit_rates'][own],opp_launched=g['launched_missiles'][opp],opp_hits=g['hit_counts'][opp],spent_time=g['spent_time'],
                            rules=probe['rules'],max_action_seconds=max(check['max_action_seconds'].values()),peak_rss_bytes=check['peak_rss_bytes']))
    assert len(out)==plan['matches']==12*UNITS
    return out,aux


def mean(x):return st.mean(x) if x else None


def auxiliary(aux):
    """補助集計（S3 design.md 5章）と、judge へ渡す仕組みの確認の値（S3の高度保持の差し替え行/試合と、その行のうち180秒以降の突破役の高度の中央値）。"""
    groups={}
    for a in aux:groups.setdefault((a['card']['block'],a['card']['opponent'],a['card']['variant']),[]).append(a)
    by={}
    for (block,opp,var),xs in sorted(groups.items()):
        w=[x for x in xs if x['win']]
        by[f'{block}/{opp}/{var}']=dict(matches=len(xs),wins=len(w),draws=sum(x['draw'] for x in xs),mean_score=mean([x['score'] for x in xs]),
            launches_per_match=mean([x['launched'] for x in xs]),hits_per_match=mean([x['hits'] for x in xs]),hit_rate=mean([x['hit_rate'] for x in xs]),
            win_score=mean([x['score'] for x in w]),win_hit_rate=mean([x['hit_rate'] for x in w]),win_launches=mean([x['launched'] for x in w]),
            win_end_time_median=st.median([x['spent_time'] for x in w]) if w else None,
            long_matches=sum(x['spent_time']>=900 for x in xs),long_wins=sum(x['win'] and x['spent_time']>=900 for x in xs),
            loss_opponent_hit_rate=mean([x['opp_hits']/x['opp_launched'] if x['opp_launched'] else 0. for x in xs if not x['win'] and not x['draw']]))
    e=[a for a in aux if a['card']['variant']=='S3'];l=[a for a in aux if a['card']['variant']=='Q2']
    keys=('rows','engaged','dual_extra','held','w2_applied','q1_applied','l1_applied','l1_records','l1_invalid','l2_applied_before_switch',
          'e1_records','e1_applied','e1_invalid','e1_striker_applied','e1_high_limit_rows','e1_kept_beyond_40km','e1_striker_kept_beyond_40km',
          'q2_records','q2_applied','q2_invalid',
          's3_records','s3_applied','s3_changed','s3_eligible_rows','s3_applied_after_180s','s3_invalid','s3_boundary')
    rules={var:{k:sum(a['rules'][k] for a in xs) for k in keys} for var,xs in (('S3',e),('Q2',l))}
    if not e:raise ValueError('no S3 matches')
    alts=[x for a in e for x in a['rules']['s3_applied_altitudes_after_180s']]
    per=lambda key:{v:rules[v][key]/len(xs) for v,xs in (('S3',e),('Q2',l))}
    eligible_median={v:(st.median([a['rules']['striker_eligible_altitude_median_after_180s'] for a in xs if a['rules']['striker_eligible_altitude_median_after_180s'] is not None]) if xs else None) for v,xs in (('S3',e),('Q2',l))}
    return dict(by_block_opponent_variant=by,rule_totals=rules,S3_rows_per_match=rules['S3']['s3_applied']/len(e),
                S3_striker_altitude_median_after_180s=st.median(alts) if alts else math.nan,S3_applied_rows_after_180s=len(alts),
                striker_eligible_rows_per_match=per('s3_eligible_rows'),striker_eligible_altitude_median_of_match_medians_after_180s=eligible_median,
                E1_rows_per_match=per('e1_applied'),E1_kept_beyond_40km_per_match=per('e1_kept_beyond_40km'),E1_striker_kept_beyond_40km_per_match=per('e1_striker_kept_beyond_40km'),
                Q1_rows_per_match=per('q1_applied'),Q2_rows_per_match=per('q2_applied'),L2_guard_rows_per_match=per('l1_applied'),
                official_limits=dict(max_action_seconds=max(a['max_action_seconds'] for a in aux),peak_rss_bytes=max(a['peak_rss_bytes'] for a in aux)),
                notes='判定に使わない（S3 design.md 5章）。仕組みの確認の値（S3_rows_per_match・S3_striker_altitude_median_after_180s）だけ judge へ渡す。H（相手Q2）の行は S3 側の値。long_matches は spent_time≥900秒。')


def analyze():
    plan=read(HERE/'plan.json');assert (HERE/'all_cases_completion.json').exists() and sha(ROOT/'experiments/2026-12-01_s3-design/judge.py')==JUDGE_SHA256
    assert plan['previous_gate']['SHA256']==sha(ROOT/plan['previous_gate']['path'])
    reports={job['id']:read(HERE/'accepted'/(job['id']+'.json')) for job in plan['jobs']}
    records,aux=collect(plan,reports)
    x=auxiliary(aux)
    result=judge.judge_stage(records,PHASE,x['S3_rows_per_match'],x['S3_striker_altitude_median_after_180s'])
    # 独立追試では、最終の判定＝探索と追試の弱いほう（S3 design.md 5章、judge.final_label）
    final=judge.final_label(read(ROOT/PREVIOUS['path'])['verdict'],result['verdict']) if PHASE=='confirmation' else None
    save(HERE/'records.json',records)
    out=dict(status='analyzed',stage=PHASE,verdict=result['verdict'],final_label=final,judge=result,auxiliary=x,matches=len(records),
             records_SHA256=sha(HERE/'records.json'),judge_SHA256=JUDGE_SHA256,
             criterion='experiments/2026-12-01_s3-design/design.md section 5 (fixed before the first POST); computed only by judge.judge_stage')
    save(HERE/'analysis.json',out);return out


if __name__=='__main__':
    o=analyze();j=o['judge']
    print(json.dumps(dict(stage=o['stage'],verdict=o['verdict'],final_label=o['final_label'],M={k:round(v,4) for k,v in j['M'].items()},lower_95=round(j['lower_95'],4),
        K_diagnostic={k:round(v,4) for k,v in j['K_diagnostic'].items()},guard_ok=j['guard_ok'],mechanism_ok=j['mechanism_ok'],S3_rows_per_match=round(o['auxiliary']['S3_rows_per_match'],2),S3_altitude_median=o['auxiliary']['S3_striker_altitude_median_after_180s'],
        limits=o['auxiliary']['official_limits']),indent=1,ensure_ascii=False))
