"""Freeze new resource/performance/ZIP cards before trained candidate scores exist."""
from pathlib import Path
from common import HERE,read,save,sha,stamp


def make():
    assert not (HERE/'comparison_plan.json').exists()
    seeds=read(HERE/'seed_binding.json')['reserved_ranges'];jobs=[];allcards=[]
    def card(phase,seed,op,color,arm):
        return dict(card_id=f'{phase}_{seed}_{op}_{color}_{arm}',phase=phase,seed=seed,opponent=op,color=color,
                    variant=arm,mode='normal' if arm=='R0' else 'measured')
    for phase in ('resource','exploration','confirmation','selected_ZIP'):
        blocks=[]
        if phase=='resource':
            for i,(op,color) in enumerate((o,c) for o in ('B26','A25','H4','BenchMark','C0') for c in ('Red','Blue')):
                blocks.append([card(phase,seeds[phase][i],op,color,a) for a in ('R0','SwitchResidual')])
            maximum=6
        elif phase in ('exploration','confirmation'):
            for op in ('B26','A25'):
                for seed in seeds[phase]:blocks.append([card(phase,seed,op,c,a) for c in ('Red','Blue') for a in ('R0','SwitchResidual')])
            maximum=8
        else:
            conditions=[(o,c) for o in ('H4','BenchMark','C0') for c in ('Red','Blue')]+[('self','Red')]
            for seed,(op,color) in zip(seeds[phase],conditions):blocks.append([card(phase,seed,op,color,'selected')])
            maximum=6
        groups=[blocks[:1]]
        for block in blocks[1:]:
            if len(groups)==1 or sum(map(len,groups[-1]))+len(block)>maximum:groups.append([])
            groups[-1].append(block)
        first=f'{phase}_001'
        for i,group in enumerate(groups,1):
            cards=[c for b in group for c in b];n=len(cards);name=f'{phase}_{i:03d}'
            job=dict(id=name,phase=phase,cards=cards,requires=[] if i==1 else [first],
                     session_seconds=min(43200,n*2400+1800),output_cap_bytes=n*4*1024**2+256*1024,
                     all_raw_cap_bytes=(n*4+1)*1024**2,replay_seconds_each=600)
            jobs.append(job);allcards.extend(cards)
    counts={phase:sum(len(j['cards']) for j in jobs if j['phase']==phase) for phase in ('resource','exploration','confirmation','selected_ZIP')}
    assert counts==dict(resource=20,exploration=160,confirmation=360,selected_ZIP=7)
    assert len({c['card_id'] for c in allcards})==547
    caps={phase:sum(j['all_raw_cap_bytes'] for j in jobs if j['phase']==phase) for phase in counts}
    budget=read(HERE/'budget.json')['new_components_bytes']
    assert caps['resource']<=budget['resource_20'] and caps['exploration']<=budget['exploration_160'] and caps['confirmation']<=budget['confirmation_360']
    assert caps['selected_ZIP']<=read(HERE/'budget.json')['existing_ZIP7_reserved_bytes']
    result=dict(status='cards_frozen_candidate_binding_pending',at=stamp(),jobs=jobs,counts=counts,caps=caps,
                protocol_sha256=sha(HERE/'protocol.json'),seed_binding_sha256=sha(HERE/'seed_binding.json'),
                resource_gate_requires_max_factor=1.5,one_candidate_before_exploration=True,confirmation_only_if_exploration_passes=True)
    save(HERE/'comparison_plan.json',result)
    return dict(counts=counts,jobs=len(jobs),caps=caps)

if __name__=='__main__':print(make())
