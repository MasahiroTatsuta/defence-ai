"""Independent native rollout/teacher/opponent/seed/readiness verification."""
import bz2,json,sys,os
from pathlib import Path

def verify(runtime,out,mode):
    assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
    import cloudpickle
    from io_utils import read,save
    from training_adapter import audit_moments
    from retention import check_episode_blocks
    from src.terminal_teacher_raw import validated_utilities
    from pmix_route import opponent,C0_MODEL_SHA,B26_MODEL_SHA
    runtime,out=map(Path,(runtime,out));root=out/mode/'Pmix'
    cfg=read(root/'config.json');report=read(root/'arm_report.json');ready=read(root/'ready.json')
    assert report['normal_shutdown'] and read(root/'process_end.json')['normal_shutdown']
    assert ready['initial_equal'] and ready['optimizer_fresh'] and ready['replay_fresh']
    assert ready['gpu_uuid']==report['gpu_uuid'] and len(ready['workers'])==2 and 'T4' in ready['gpu_name']
    assert all(w['initial_equal'] and not w['cuda'] and w['threads']==1 and w['tensors']==339 for w in ready['workers'])
    files=sorted((root/'episodes').glob('*/episode.json'))
    assert len(files)==report['completed_matches'] and len(files)>=(8 if mode=='smoke' else 16)
    if mode=='smoke':assert len(files)==report['issued_matches']==8
    issued=[json.loads(s) for s in (root/'issued.jsonl').read_text().splitlines() if s]
    assert len(issued)==report['issued_matches'] and len({r['index'] for r in issued})==len(issued)
    assert len(issued)<=cfg['pool']['max_issued']
    for i,row in enumerate(issued):assert row['index']==i and row['seed']==cfg['pool']['seed']+i
    assert not list((root/'numeric_diagnostics').rglob('failure.json')) and not list((root/'episodes').glob('*/failure.json'))
    witnessed=[]
    for file in files:
        ep=read(file);info=ep['generation'];index=info['index'];assert 0<=index<len(issued)
        assert info==issued[index]
        record=read(file.parent/'terminal_score_probe.json');teacher=read(file.parent/'terminal_teacher.json')
        validated_utilities(record)
        assert teacher['schema']=='o1-raw-terminal-teacher-v1' and teacher['arm']=='Ctrain' and teacher['dense_actor_return_weight']==1
        assert teacher['teacher_outcome']==record['legacy_outcome']==ep['outcome']
        kind=opponent('Pmix',index);adapter=ep['adapter']
        assert info['opponent_kind']==adapter['opponent_kind']==kind
        if kind!='H4':assert adapter['verified_opponent_weight_sha256']==(C0_MODEL_SHA if kind=='C0' else B26_MODEL_SHA) and adapter['submitted_policy_calls']>0
        else:assert adapter.get('verified_opponent_weight_sha256') is None
        blocks=check_episode_blocks(file,ep,audit_moments,lambda b:cloudpickle.loads(bz2.decompress(b)))
        if mode=='smoke':assert blocks['pruned_blocks']==0
        context=read(root/'initial_contexts'/f'{index:04d}.json')
        assert context['seed']==context['expected_seed']==info['seed']==cfg['pool']['seed']+index
        witnessed.append(dict(index=index,seed=info['seed'],opponent=kind,color=info['learner_color'],blocks=blocks))
    if mode=='smoke':assert {(r['opponent'],r['color']) for r in witnessed}=={(o,c) for o in ('H4','C0','B26') for c in ('Blue','Red')}
    drain=read(root/'replay_drain.json');assert drain['status']=='passed' and drain['records']==drain['expected_records']==4*len(files) and drain['untrainable_records']==0
    save(Path(os.environ.get('SEMANTIC_REPORT_DIR',str(out)))/'rollout_verification.json',dict(status='passed',mode=mode,matches=len(files),issued=len(issued),witnessed=witnessed,teacher='unchanged legacy outcome and dense return',performance_samples_added=0))

if __name__=='__main__':verify(*sys.argv[1:])
