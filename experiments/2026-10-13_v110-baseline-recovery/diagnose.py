"""検査済み300原票の終端診断。事後記述のみ、介入・性能追加なし。"""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/'experiments/2026-10-12_v110-baseline-resume'
OLD = ROOT/'experiments/2026-10-12_v110-baseline'
sys.path.insert(0,str(BASE))
from common import plan, read, save, sha, stamp


def main():
    verification = read(HERE/'verification.json')
    assert verification['status'] == 'all_300_baseline_matches_independently_verified'
    for name,digest in verification['source_sha256'].items(): assert sha(ROOT/name)==digest
    groups = {}; draws = []; count=0
    for job in plan()['jobs']:
        origin = OLD if job.get('reused_from') else BASE
        run, = (origin/job['name']/'recovered/files').glob(job['run_prefix']+'*')
        for dest in sorted((run/'matches').iterdir()):
            card = read(dest/'card.json'); raw_path=dest/'0/validation_results.json'
            raw=read(raw_path); detail, = raw['details'].values(); d=detail['diagnostics']
            assert not detail['error']
            own=card['color']; opponent='Blue' if own=='Red' else 'Red'
            outcome='draw' if raw['draw'] else 'win' if raw['win'] else 'loss'
            group=groups.setdefault(card['condition'],dict(ends=Counter(),timeup=[]))
            group['ends'][(outcome,detail['endReason'])]+=1;count+=1
            if outcome=='draw':
                assert detail['endReason']=='TIMEUP'
                row=dict(card=card,own_launched=d['launched_missiles'][own],opponent_launched=d['launched_missiles'][opponent],
                    own_hits=d['hit_counts'][own],opponent_hits=d['hit_counts'][opponent],spent_time=d['spent_time'],
                    num_alives=detail['numAlives'],raw_path=str(raw_path.relative_to(ROOT)),raw_sha256=sha(raw_path))
                group['timeup'].append(row)
                if card['condition']=='L50_BenchMark':draws.append(row)
    assert count==300 and len(draws)==25
    output={}
    for condition,group in groups.items():
        aggregate=read(BASE/'aggregate.json')['conditions'][condition]
        ends=[dict(outcome=k[0],end_reason=k[1],matches=n) for k,n in sorted(group['ends'].items())]
        assert sum(item['matches'] for item in ends)==100
        for outcome in ('win','loss','draw'):
            assert sum(item['matches'] for item in ends if item['outcome']==outcome)==aggregate['outcomes'][outcome]
        times=group['timeup']; stats={}
        for key in ('own_launched','opponent_launched','own_hits','opponent_hits'):
            values=[r[key] for r in times]
            if values:stats[key]=dict(total=sum(values),min=min(values),max=max(values),mean=str(Decimal(sum(values))/len(values)))
        output[condition]=dict(ends=ends,timeup_matches=len(times),timeup_diagnostics=stats)
    report=dict(status='verified_terminal_outcomes_described',checked_at=stamp(),matched_raw_results=300,
        conditions=output,l50_benchmark_timeup_records=draws,
        timeup_with_no_L50_launch=sum(r['own_launched']==0 for r in draws),
        timeup_with_no_L50_hit=sum(r['own_hits']==0 for r in draws),
        posthoc=True,performance_samples_added=0,causal_explanation_confirmed=False,
        note='終端の発射・命中数だけでは、機動/探知/追尾/NN射撃判断の原因を特定できない。',
        source_sha256=sha(Path(__file__)),baseline_verification_sha256=sha(HERE/'verification.json'))
    save(HERE/'terminal_diagnostics.json',report)
    print({k:report[k] for k in ['matched_raw_results','timeup_with_no_L50_launch','timeup_with_no_L50_hit']})


if __name__=='__main__':
    main()
