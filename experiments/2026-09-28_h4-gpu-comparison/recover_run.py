"""保存版1の成功A/失敗Bを独立回収。torch/Ray/ASRC/TensorFlowは起動しない。"""
import ast
from collections import Counter, OrderedDict
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import pickle
import re
import shutil
import sys
import types
import zipfile
import numpy as np
import yaml
sys.modules['tensorboard.compat.notf']=types.ModuleType('tensorboard.compat.notf')
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
from build_notebook import HERE,ROOT,BASE

WEIGHT_SHA='0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def codes(p):return [ast.dump(ast.parse(''.join(c['source']))) for c in read(p)['cells'] if c['cell_type']=='code']
def storages(p):
    with zipfile.ZipFile(p) as z:return {n.split('/',1)[1]:z.read(n) for n in z.namelist() if '/data/' in n}


class MetadataOnly(pickle.Unpickler):
    """既知のstate_dict記述だけを読む。torchのimport・任意global実行を禁止。"""
    def find_class(self,module,name):
        if (module,name)==('collections','OrderedDict'):return OrderedDict
        if module=='torch' and name in ('FloatStorage','LongStorage'):return name
        if (module,name)==('torch._utils','_rebuild_tensor_v2'):
            return lambda storage,offset,size,stride,*rest:dict(storage=storage,offset=offset,size=size,stride=stride)
        raise ValueError('unsupported pickle global: '+module+'.'+name)
    def persistent_load(self,pid):
        assert len(pid)==5 and pid[0]=='storage' and pid[1] in ('FloatStorage','LongStorage')
        return dict(dtype=pid[1],key=pid[2],count=pid[4])


def storage_finiteness(p):
    with zipfile.ZipFile(p) as z:
        name,=[n for n in z.namelist() if n.endswith('/data.pkl')];prefix=name.rsplit('/',1)[0]+'/'
        assert z.read(prefix+'byteorder')==b'little'
        state=MetadataOnly(io.BytesIO(z.read(name))).load();seen={};bad=[]
        for key,t in state.items():
            st=t['storage'];dt='<f4' if st['dtype']=='FloatStorage' else '<i8'
            a=np.frombuffer(z.read(prefix+'data/'+st['key']),dtype=dt);assert len(a)==st['count']
            seen[st['key']]=st['dtype']
            if not np.isfinite(a).all():bad.append(key)
        return dict(tensors=len(state),storage_blocks=len(seen),all_finite=not bad,nonfinite_tensor_names=bad,
                    method='restricted metadata parse and NumPy storage scan; not torch.load')


def audit_arm(out,mode):
    audits=[read(p) for p in (out/'episode_audit').glob('*.json')]
    rows=[]
    for p in out.glob('training/*/matches/matches*.csv'):
        with p.open() as f:rows.extend(csv.DictReader(f))
    assert len(rows)>14 and len(audits)>=len(rows)
    if mode=='control':assert len(audits)==len(rows)
    assert sorted(int(r['Episode']) for r in rows)==list(range(1,len(rows)+1))
    counts=Counter();sides=Counter();keys=Counter();cards={}
    for a in audits:
        assert a['h4_excluded_from_learning'] and a['trainable_players']==4 and a['policy_map'].count('Learner')==4 and a['steps']>0
        c=a['match_info'];tag=c['comparison'];i=tag['index'];assert i not in cards;cards[i]=c
        assert tag['mode']==mode and tag['seed']==26092810+i
        own='Blue' if i%2==0 else 'Red';enemy='Red' if own=='Blue' else 'Blue';t=c['teams']
        assert t[own]['Policy']=='Learner' and t[own]['Weight']==-1 and t[own]['Suffix']==''
        op=t[enemy];assert (op['Policy']=='H4')==(mode=='h4_half' and i%4<2)
        assert op['Policy'] in ('H4','Initial','Learner')
        if op['Policy']=='Learner':assert op['Weight']>=0 and op['Suffix']=='_Past_'+enemy
        else:assert op['Weight']==-1 and op['Suffix']==''
        counts[op['Policy']]+=1;sides[own]+=1;keys[(t['Blue']['Policy'],t['Red']['Policy'],a['steps'])]+=1
    assert sorted(cards)==list(range(len(cards)))
    def label(s):return next(n for n in ('Learner','Initial','H4') if s.startswith(n))
    csv_keys=Counter((label(r['Blue']),label(r['Red']),int(r['numSteps'])) for r in rows)
    assert not (csv_keys-keys)
    pending=keys-csv_keys
    assert sum(pending.values())==len(audits)-len(rows)
    regs=[read(p) for p in (out/'process_initialization').glob('*.json')]
    assert len(regs)==3 and all(r['h4_registered'] and r['episode_audit_installed'] for r in regs)
    csv_opponents=Counter('H4' if 'H4' in row['Blue']+row['Red'] else 'Initial' if 'Initial' in row['Blue']+row['Red'] else 'Learner' for row in rows)
    return dict(generated_matches=len(rows),audited_episodes=len(audits),training_opponents=dict(csv_opponents),
                audited_opponents=dict(counts),learner_sides=dict(sides),audits_not_in_csv=sum(pending.values()),
                unrecorded_audit_keys=[dict(Blue=k[0],Red=k[1],steps=k[2],count=v) for k,v in pending.items()],
                audited_steps=sum(a['steps'] for a in audits),registered_processes=len(regs)),cards


def main(source):
    raw,=(source/'files').glob('gpu_h4_compare_*');s=read(raw/'summary.json');meta=read(source/'kernel-metadata.json')
    assert meta['ref']=='masahirotatsuta/defence-ai7' and meta['currentVersionNumber']==1 and meta['enableGpu'] and meta['enableInternet']
    assert s['status']=='failed' and s['comparison_revision']==1 and s['reason']=='時間制限: training.log'
    assert codes(source/'defence-ai7.ipynb')==codes(ROOT/'kaggle_nb/notebooks/gpu_h4_comparison.ipynb')
    expected=read(HERE/'manifest.json');base=expected['source_manifest']
    assert s['base_source_sha256']==base['source_sha256'] and s['wheel_sha256']==base['wheel_sha256']
    assert s['base_manifest_sha256']==expected['base_manifest_sha256']
    hashes=dict(base['source_sha256'])
    for name,digest in expected['helper_sha256'].items():
        assert sha(HERE/name)==digest;hashes['helpers/'+name]=digest
    assert s['source_sha256']==hashes
    for name,digest in hashes.items():assert sha(raw/'payload'/name)==digest,name
    assert sha(raw/'Learner-50.pth')==s['initial_weight_sha256']==WEIGHT_SHA
    configs={arm:yaml.safe_load((raw/arm/'training_config.yaml').read_text()) for arm in ('A_control','B_h4')}
    for arm,c in configs.items():
        assert c['train_args']['Learner']['time_limit']==10800 and c['train_args']['Learner']['epochs']==-1
        assert c['match_maker_args']['comparison_mode']==('control' if arm=='A_control' else 'h4_half')
        c['save_dir']='<save>';c['policy_config']['Learner']['initial_weight']='<weight>';c['match_maker_args']['comparison_mode']='<mode>'
    assert configs['A_control']==configs['B_h4']
    env=read(raw/'environment_check.json');assert env['status']=='passed' and env['cuda_backward']
    assert env['versions']['torch']=='2.7.0' and env['versions']['ray']=='2.46.0'
    pre={color:read(raw/'B_h4'/f'preflight_{color}.json') for color in ('Blue','Red')}
    assert all(p['status']=='passed' and p['all_h4_actions_equal'] and p['initial_weight_sha256']==WEIGHT_SHA for p in pre.values())
    initial=storages(raw/'Learner-50.pth');analysis={};cards={};weight_scans={}
    for arm,mode in (('A_control','control'),('B_h4','h4_half')):
        out=raw/arm;r,cards[arm]=audit_arm(out,mode);log=(out/'training.log').read_text()
        directory,=out.glob('training/*/logs/Learner');acc=EventAccumulator(str(directory),size_guidance={'scalars':0}).Reload()
        updates=acc.Scalars('trainer/num_updates');losses=[v.value for t in acc.Tags()['scalars'] if t.startswith('trainer/loss/') for v in acc.Scalars(t)]
        assert updates and losses and all(math.isfinite(v.value) for v in updates) and all(map(math.isfinite,losses))
        last_updates=int(max(v.value for v in updates));assert last_updates==int(re.findall(r'updated model\((\d+)\)',log)[-1])
        numbered=[(int(m[1]),p) for p in out.glob('training/*/policies/checkpoints/Learner-*.pth') if (m:=re.fullmatch(r'Learner-(\d+)\.pth',p.name))]
        epoch,last=max(numbered);last_elapsed=float(re.findall(r'elapsedTime ([0-9.]+) sec\.',log)[-1])
        assert sha(out/'Learner-50.pth')==WEIGHT_SHA
        zero,=out.glob('training/*/policies/weight_pool/Learner-0.pth');assert storages(zero)==initial
        final=storages(last);assert set(final)==set(initial) and final!=initial
        latest,=out.glob('training/*/policies/checkpoints/Learner-latest.pth');assert storages(latest)==final
        for p in out.rglob('*.pth'):weight_scans[str(p.relative_to(raw))]=dict(sha256=sha(p),**storage_finiteness(p))
        assert all(v['all_finite'] for k,v in weight_scans.items() if k.startswith(arm+'/'))
        r.update(last_saved_epoch=epoch,last_reported_optimizer_updates=last_updates,last_reported_elapsed_seconds=last_elapsed,
                 finite_logged_loss_samples=len(losses),checkpoint=str(last.relative_to(raw)),checkpoint_sha256=sha(last),
                 initial_storage_blocks_equal=len(initial),changed_storage_blocks=sum(final[k]!=initial[k] for k in initial))
        if arm=='A_control':
            check=read(out/'checkpoint_check.json');assert check==s['arms'][arm]['checkpoint_check']
            assert check['status']=='passed' and check['reached_target'] and check['initial_weight_verified'] and check['cpu_load']
            assert check['sha256']==sha(last) and check['epoch']==epoch and check['optimizer_updates']==last_updates
            assert check['generated_matches']==r['generated_matches'] and check['finite_loss_samples']==len(losses)
            assert check['training_opponents']==r['training_opponents'] and check['training_elapsed_seconds']==last_elapsed
            assert 'Time limit reached.' in log and 'Learner finished server' in log
            fatal=r'Traceback \(most recent call last\)|ActorDiedError|RayTaskError|CUDA out of memory|RuntimeError:|std::exception'
            for p in [out/'training.log',*(out/'ray_logs').glob('worker-*')]:assert not re.search(fatal,p.read_text()),p.name
            r.update(status='recovered_passed_arm_only',cpu_load_verified_on_kaggle=True,fatal_training_errors=0)
        else:
            assert 'Exception in thread Thread-2 (run)' in log and 'Expected parameter logits' in log and 'nan, nan, nan' in log
            assert 'Time limit reached.' not in log and 'Learner finished server' not in log
            assert not (out/'checkpoint_check.json').exists() and not (out/'ray_logs').exists()
            r.update(status='failed_nonfinite_logits_then_timeout',cpu_load_verified_on_kaggle=False,
                     saved_checkpoint_use='diagnosis_only_not_matched_duration',thread_tracebacks=log.count('Traceback (most recent call last)'),
                     checkpoint_check_missing=True,actor_logs_missing=True,exact_failure_update_unknown=True)
        analysis[arm]=r
    common=sorted(cards['A_control'].keys()&cards['B_h4'].keys())
    for i in common:
        a=cards['A_control'][i];b=cards['B_h4'][i];assert a['common']==b['common']
        for team in ('Blue','Red'):assert a['teams'][team]['InitialState']==b['teams'][team]['InitialState']
    assert sorted(str(p.relative_to(raw)) for p in raw.glob('*/training/*/policies/checkpoints/Learner-*.pth'))==s['saved_checkpoints']
    weight_scans['Learner-50.pth']=dict(sha256=WEIGHT_SHA,**storage_finiteness(raw/'Learner-50.pth'))
    result=dict(status='recovered_failed_comparison',run_id=raw.name,kaggle_version=1,comparison_revision=1,
                elapsed_seconds=s['elapsed_seconds'],arms=analysis,matched_initial_cards=len(common),
                preflight_matches=2,h4_preflight_actions=sum(p['policy_calls']['H4'] for p in pre.values()),
                verified_source_files=len(hashes),weight_files_scanned=len(weight_scans),
                note='A正常/B未完了。B途中重みの格納有限性はtorchロード・性能・正常時間終了を保証しない。NaNの起源は未確定。')
    extras=['defence-ai7.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json']
    files=[p for p in raw.rglob('*') if p.is_file()]+[source/n for n in extras]
    for p in files:assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}|X-Goog-Signature=|X-Amz-Signature=',p.read_bytes()),p.name
    out=HERE/'recovered'/raw.name;assert not out.exists()
    weights=ROOT/'checkpoints/2026-09-28_h4-gpu-comparison'/raw.name;catalogue={}
    for p in files:
        rel=p.relative_to(raw) if p.is_relative_to(raw) else Path(p.name);dest=(weights if p.suffix=='.pth' else out)/rel
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
        catalogue[str(rel)]=dict(sha256=sha(dest),local_path=str(dest.relative_to(ROOT)),bytes=dest.stat().st_size)
    (out/'recovery.json').write_text(json.dumps(dict(analysis=result,files=catalogue,checkpoint_before_recovery='5da31ed'),ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    (out/'analysis.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    (out/'weight_storage_scan.json').write_text(json.dumps(weight_scans,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1','tensorflow'))
    print(json.dumps(dict(result,archived_files=len(catalogue)),ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
