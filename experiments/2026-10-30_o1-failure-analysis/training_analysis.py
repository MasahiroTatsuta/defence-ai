"""凍結済み本学習原票から分布・設定を集計する。ML/Ray importなし。"""
import collections,hashlib,json,statistics,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
PINS={}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):
    p=Path(p);PINS[str(p.relative_to(ROOT))]=sha(p)
    return json.loads(p.read_bytes())
def dump(name,value):(HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def main():
    proof=read(ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/main_proof.json')
    native=Path(proof['native_root'])
    archive=native.parents[1]
    inventory=read(archive/'inventory.json')
    def checked(p):
        p=Path(p);entry=inventory[str(p.relative_to(archive))]
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256']
        return read(p)
    all_arms={};shared={}
    for arm in ['Ctrain','O1_raw']:
        root=native/'main'/arm
        config=checked(root/'config.json');report=checked(root/'arm_report.json')
        train=config['train_args']['Learner'];matrix=collections.Counter();scores=collections.defaultdict(list);utilities=[];legacy_values=[];umax=0;outside=0;episodes=[]
        for folder in sorted((root/'episodes').iterdir()):
            if not folder.is_dir():continue
            episode=checked(folder/'episode.json');probe=checked(folder/'terminal_score_probe.json');teacher=checked(folder/'terminal_teacher.json')
            gen=episode['generation'];color=gen['learner_color'];opponent=gen['opponent']['Policy']
            assert episode['status']=='passed' and probe['status']=='complete' and teacher['status']=='passed'
            assert not teacher['clipping'] and not teacher['normalization'] and teacher['reward_and_moments_unchanged']
            assert teacher['changed_fields']==(['outcome'] if arm=='O1_raw' else [])
            assert teacher['teacher_outcome']==(teacher['official_utility'] if arm=='O1_raw' else teacher['legacy_outcome'])
            values=probe['official']['utilities'];absmax=max(abs(x) for x in values.values());umax=max(umax,absmax);outside+=int(absmax>1)
            matrix[opponent+'/'+color]+=1;scores[opponent+'/'+color].append(probe['official']['scores'][color])
            player=next(k for k,v in probe['player_teams'].items() if v==color)
            utilities.append(values[color]);legacy_values.append(teacher['legacy_outcome'][player])
            episodes.append(dict(index=gen['index'],seed=gen['seed'],opponent=opponent,color=color,model_epoch=episode['model_epoch'],steps=episode['steps'],scenario_sha256=gen['scenario_sha256'],initial_state_sha256=episode['initial_state_sha256']))
        assert len(episodes)==report['completed_matches']==proof['arms'][arm]['completed_matches']
        shared[arm]={r['index']:r for r in episodes}
        all_arms[arm]=dict(opponent_color_counts=dict(matrix),completed_matches=len(episodes),raw_utility_outside_unit_interval_episodes=outside,max_absolute_raw_utility=umax,mean_absolute_raw_utility=statistics.mean(abs(x) for x in utilities),unit_magnitude_shrunk_episodes=sum(abs(u)<abs(v) for u,v in zip(utilities,legacy_values)),sign_disagreement_vs_legacy_episodes=sum(u*v<0 for u,v in zip(utilities,legacy_values)),training_scores_not_controlled_evaluation={k:dict(n=len(v),mean=statistics.mean(v)) for k,v in scores.items()},train_args=train,arm_report=report,episodes=episodes)
    both=sorted(set(shared['Ctrain'])&set(shared['O1_raw']))
    for i in both:
        for key in ['seed','opponent','color','scenario_sha256','initial_state_sha256']:assert shared['Ctrain'][i][key]==shared['O1_raw'][i][key]
    original=ROOT/'submissions/learnerr0_e30_20261030_ready.zip';PINS[str(original.relative_to(ROOT))]=sha(original)
    with zipfile.ZipFile(original) as z:base_checkpoint=json.loads(z.read('checkpoint.json'))
    source=ROOT/'experiments/2026-10-29_o1-raw-main/bundles/o1_raw_learning_sources.zip';PINS[str(source.relative_to(ROOT))]=sha(source)
    assert PINS[str(source.relative_to(ROOT))]==proof['source_archive_sha256']
    with zipfile.ZipFile(source) as z:
        train=z.read('repo/handyrl/train.py').decode();losses=z.read('repo/handyrl/losses.py').decode()
        assert "args['lambda'], 1, clipped_rhos" in train and "args['lambda'], args['gamma'], clipped_rhos" in train
        assert 'summed_advantages = actor_advantage(advantages, args, batch)' in train
        for name in ['repo/handyrl/train.py','repo/handyrl/losses.py']:
            PINS[str(source.relative_to(ROOT))+'!'+name]=hashlib.sha256(z.read(name)).hexdigest()
    result=dict(status='verified_saved_training_records_only',arms=all_arms,shared_scenarios_and_initial_physics_checked=len(both),base_r0_checkpoint=base_checkpoint,extra_training_or_matches=0,interpretation='training scores use changing asynchronous policies; not fixed-weight performance; equal episode/color counts do not guarantee equal replay sampling or gradient contribution')
    dump('training_summary.json',result);dump('training_source_pins.json',PINS)
    print(json.dumps({k:{x:v[x] for x in ['completed_matches','opponent_color_counts','max_absolute_raw_utility','raw_utility_outside_unit_interval_episodes']} for k,v in all_arms.items()},ensure_ascii=False))
if __name__=='__main__':main()
