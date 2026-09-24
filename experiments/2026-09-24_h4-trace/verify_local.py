"""実シミュレータなしでログ/再現性ゲート/4セル連結/失敗保存を検証する。"""
import ast
import contextlib
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import random
import shutil
import sys
import tempfile
import time
import types
import uuid
from unittest.mock import patch

from build_notebook import build, ROOT, HERE
from compare_trace import compare
from trace_io import Recorder, ReferenceNormalizer, encoded, save
import trace_validate

OFF = ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_offline_20260923T152033Z_14d16c'
PREP = ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3'


class Fighter:
    def __init__(self,name,identity):
        self.name,self.identity=name,identity
        self.remMsls=4
    def getFullName(self):return self.name
    def getTeam(self):return self.name.split('/')[0]
    def getUUIDForTrack(self):return self.identity
    def isAlive(self):return True
    def pos(self):return [1.,2.,3.]
    def vel(self):return [4.,5.,6.]
    def observables(self):
        identity=str(uuid.UUID(hashlib.md5(self.identity.encode()).hexdigest()))
        return {'sensor':{'mws':{'track':[], 'motion':{'crs':dict(
            m='00000000-0000-0000-0000-000000000001',e=identity,valid=True)}}}}


class Missile:pass


class Agent:
    def getFullName(self):return 'Red_agent'
    def observables(self):return {'Red/F1':{'decision':{'Fire':[False,{'truth':'00000000-0000-0000-0000-000000000000'}]}}}


class Manager:
    def __init__(self,suffix):
        self.assets=[Fighter(f'{c}/{n}',f'{c}_{n}_{suffix}') for c in ['Red','Blue'] for n in ['F1','F2','F3','F4','E']]
        self.t=0
    def getAssets(self):return [lambda a=a:a for a in self.assets]
    def getAgents(self):return [lambda:Agent()]
    def getElapsedTime(self):return self.t
    def getManagerConfig(self):return lambda:{'seed':123}
    def getFactoryModelConfig(self,flag):assert flag;return lambda:{'same':True}


def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,RuntimeError,ValueError,FileNotFoundError,TimeoutError):return
    raise AssertionError('invalid case accepted')


def execute(code,ns):
    with contextlib.redirect_stdout(io.StringIO()):exec(code,ns)


def reference_regressions():
    """保存版3の全フレームと、参照関係/数値を変えた負例で誤判定修正を確認。"""
    from recover_failure import compare_raw_traces
    archive=HERE/'recovered/h4_trace_20260924T074141Z_9a0a3a'
    summary=json.loads((archive/'summary.json').read_text())
    pair=[archive/row['directory'] for row in summary['matches']]
    result=compare_raw_traces(pair)
    assert result['frames_per_match']==430 and result['raw_reference_differences']==9088
    expected=json.loads((archive/'analysis.json').read_text())['trace_analysis']
    assert result['normalized_trace_sha256']==expected['normalized_trace_sha256']

    def uuid(n):return f'00000000-0000-0000-0000-{n:012x}'
    def ref(m,e):return dict(crs=dict(m=uuid(m),e=uuid(e),valid=True))
    first=dict(a=ref(1,2),b=ref(1,3),c=ref(1,2))
    renamed=dict(a=ref(4,5),b=ref(4,6),c=ref(4,5))
    a,b=ReferenceNormalizer(),ReferenceNormalizer()
    assert a.normalize(first)==b.normalize(renamed)
    assert a.normalize(a.normalize(first))==a.normalize(first)  # Recorderの二重適用
    for field,member,value in [('c','e',6),('a','e',7),('a','m',7)]:
        changed=copy.deepcopy(renamed);changed[field]['crs'][member]=uuid(value)
        assert a.normalize(first)!=b.normalize(changed)
    for change in ['alias','manager','valid','unknown']:
        changed=copy.deepcopy(first)
        if change=='alias':changed['b']=copy.deepcopy(first['a'])
        elif change=='manager':changed['b']['crs']['m']=uuid(9)
        elif change=='valid':changed['a']['crs']['valid']=False
        else:changed['unrelated_uuid']=uuid(8)
        assert ReferenceNormalizer().normalize(first)!=ReferenceNormalizer().normalize(changed)
    # 実ログの初期状態で微小な位置/速度/MWS差、stepの行動/標的差を拒否。
    with gzip.open(pair[0]/'trace.jsonl.gz','rt') as stream:
        initial=json.loads(next(stream));step=json.loads(next(stream))
    for name,frame,path in [
        ('position',initial,('state','fighters','Blue/BlueFighter1','pos',0)),
        ('velocity',initial,('state','fighters','Blue/BlueFighter1','vel',0)),
    ]:
        # 名前は実ログから選び、特定の機体命名へ依存しない。
        path=path[:2]+(next(iter(frame['state']['fighters'])),)+path[3:]
        changed=copy.deepcopy(frame);node=changed
        for k in path[:-1]:node=node[k]
        node[path[-1]]+=1e-9
        assert encoded(ReferenceNormalizer().normalize(frame))!=encoded(ReferenceNormalizer().normalize(changed)),name
    for field in ['actions','mws','target']:
        changed=copy.deepcopy(step)
        if field=='actions':changed['actions']={'mutation':1}
        elif field=='mws':next(iter(changed['state']['fighters'].values()))['mws']={'mutation':1e-12}
        else:changed['state']['decisions']={'mutation':{'Fire':[True,{'truth':'Blue/changed'}]}}
        assert encoded(ReferenceNormalizer().normalize(step))!=encoded(ReferenceNormalizer().normalize(changed)),field
    print('CRS regression: real 430 frames equal; reference relationship/numeric/action mutations rejected')


def wrapper_fixture(tmp):
    """wrapper本体も実行。ただしASRCAISim1/torch/numpyは明示的な偽物。"""
    class RNG:
        def seed(self,n):self.value=n
        def get_state(self):return ('fixture',[self.value])
    np=types.ModuleType('numpy');np.random=RNG()
    torch=types.ModuleType('torch')
    torch.set_num_threads=lambda n:None
    torch.use_deterministic_algorithms=lambda b:None
    torch.manual_seed=lambda n:setattr(torch,'seed',n)
    torch.get_rng_state=lambda:[torch.seed]
    torch.are_deterministic_algorithms_enabled=lambda:True
    src=types.ModuleType('src');fight=types.ModuleType('src.fight');src.fight=fight
    sent={'Red_agent':{'turn':1}}
    class Env:
        def __init__(self):self.manager=Manager('wrapper')
        def reset(self):return ('observation','info')
        def step(self,actions):
            assert actions is sent
            self.manager.t+=3
            return ('obs','reward','done','truncated','info')
    class Fight:
        def __init__(self,config):
            assert config['seed']==123
            self.env=Env();self.matchInfo={'fixture':True}
    fight.Fight=Fight
    fight.wrap_get_action_from_obs=lambda args,timeout:sent
    asrc=types.ModuleType('ASRCAISim1');core=types.ModuleType('ASRCAISim1.core')
    core.Fighter,core.Missile=Fighter,Missile;asrc.core=core
    def run_validator(*args,**kwargs):
        f=fight.Fight({})
        assert f.env.reset()==('observation','info')
        actions=fight.wrap_get_action_from_obs(('Red',),3.0)
        assert f.env.step(actions)==('obs','reward','done','truncated','info')
    old_random=random.getstate()
    modules={'numpy':np,'torch':torch,'src':src,'src.fight':fight,'ASRCAISim1':asrc,'ASRCAISim1.core':core}
    dest=tmp/'wrapper';dest.mkdir()
    with patch.dict(sys.modules,modules), patch.dict('os.environ',{'PYTHONHASHSEED':'123'}), \
         patch.object(trace_validate.os,'sched_getaffinity',return_value={0,1,2,3,4},create=True), \
         patch.object(trace_validate.os,'sched_setaffinity',create=True) as affinity, \
         patch('sys.argv',['trace_validate.py',str(dest),'123']), \
         patch.object(trace_validate.runpy,'run_path',side_effect=run_validator):
        trace_validate.main()
        affinity.assert_called_once_with(0,[0,1,2,3])
    random.setstate(old_random)
    assert json.loads((dest/'trace_manifest.json').read_text())['completed']
    assert len(json.loads((dest/'metrics.json').read_text())['team_action_seconds']['Red'])==1
    assert json.loads((dest/'rng_initial.json').read_text())['seed']==123
    assert sent=={'Red_agent':{'turn':1}}


def main():
    reference_regressions()
    codes,spec=build()
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        wrapper_fixture(tmp)
        for repeat in range(2):
            dest=tmp/f'trace{repeat}';dest.mkdir()
            manager=Manager(str(repeat));rec=Recorder(dest,Fighter,Missile)
            rng=random.getstate()
            rec.reset(manager,{'diagnostic':True});manager.t=3
            actions={'Red_agent':{'turn':1}}
            before=json.dumps(actions)
            rec.after_step(manager,actions,0)
            assert json.dumps(actions)==before and random.getstate()==rng
            report=rec.close(True)
            assert report['canonicalization_version']==2
            assert len(json.loads((dest/'coordinate_ids.json').read_text())['coordinates'])==10
            frames=[json.loads(line) for line in gzip.open(dest/'trace.jsonl.gz','rt')]
            assert len(frames)==2 and report['frames']==report['steps']+1
            assert frames[1]['actions']==actions
            assert frames[0]['state']['decisions']['Red_agent']['Red/F1']['Fire'][1]['truth']=='NO_TARGET'
            raw=gzip.open(dest/'trace.jsonl.gz','rb').read()
            assert hashlib.sha256(raw).hexdigest()==report['trace_sha256']
            source=OFF/'matches/0_H4_Red'
            shutil.copytree(source/'0',dest/'0')
            save(dest/'rng_initial.json',{'seed':123})
        assert compare(tmp/'trace0',tmp/'trace1')['matched']
        report_path=tmp/'trace1/trace_manifest.json';original=json.loads(report_path.read_text())
        for key in ['trace_sha256','config_sha256','initial_state_sha256']:
            save(report_path,dict(original,**{key:'mismatch'}));assert not compare(tmp/'trace0',tmp/'trace1')['matched']
        save(report_path,original)
        save(tmp/'trace1/rng_initial.json',{'seed':124});assert not compare(tmp/'trace0',tmp/'trace1')['matched']
        small=tmp/'small';small.mkdir();rec=Recorder(small,Fighter,Missile,limit=1)
        reject(rec.write,{'too':'large'});assert rec.close(False)['completed'] is False
        invalid=tmp/'nan';invalid.mkdir();rec=Recorder(invalid,Fighter,Missile)
        reject(rec.write,{'value':float('nan')});rec.close(False)
        # 同じrun内の2回目reset、初期機欠損は停止。
        invalid=tmp/'reset';invalid.mkdir();rec=Recorder(invalid,Fighter,Missile)
        manager=Manager('x');rec.reset(manager,{})
        reject(rec.reset,manager,{});rec.close(False)
        # 実行済みbundleの実ソース/ZIPをInputとして4セル連結。Kaggle部分のみ模擬。
        inputs=tmp/'input';bundle=inputs/'submission_runtime_bundle';bundle.mkdir(parents=True)
        source=PREP/'submission_runtime_bundle'
        for name in ['payload','helpers','bundle_manifest.json']:(bundle/name).symlink_to(source/name)
        zip_name='learner50_20260923_candidate.zip'
        (bundle/zip_name).symlink_to(ROOT/'submissions'/zip_name)
        work=tmp/'work';work.mkdir()
        cell1=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("find_inputs('/kaggle/input',",f'find_inputs({str(inputs)!r},')
        # runtimeのpsutil importを避け、外部processを一切起動しない。
        runtime=types.ModuleType('runtime');runtime.save=save;runtime.run=lambda *a,**k:None
        with patch.dict(sys.modules,{'runtime':runtime}), patch('socket.create_connection',side_effect=OSError('fixture offline')):
            ns={};execute(cell1,ns)
        assert ns['state']['status']=='zip_prepared' and ns['state']['planned_matches']==8
        def fake_run(command,logfile,**kwargs):
            logfile.write_text('fixture only\n')
            assert kwargs['deadline']==ns['DEADLINE']
            if command[1].endswith('restore_runtime.py'):return 0.1
            assert kwargs['env']['MPLBACKEND']=='Agg' and kwargs['env']['PIP_NO_INDEX']=='1'
            if command[1:3]==['-m','pip']:
                assert command[3]=='freeze';return 0.1
            if command[1].endswith('check_runtime.py'):
                shutil.copy2(OFF/'environment.json',Path(command[2]));return 0.1
            assert command[1].endswith('trace_validate.py')
            assert command[command.index('--time-out')+1]=='3.0'
            assert command[command.index('--memory-limit')+1]=='7.5'
            assert command[command.index('--opponent-module-path')+1]=='H4'
            assert command[command.index('--make-log')+1]=='0'
            assert kwargs['env']['PYTHONHASHSEED']==command[3]
            assert kwargs['timeout']==600
            dest=Path(command[2]);color=command[command.index('--color')+1]
            src=OFF/f'matches/0_H4_{color}'
            shutil.copytree(src/'0',dest/'0')
            shutil.copy2(src/'metrics.json',dest/'metrics.json')
            save(dest/'trace_manifest.json',dict(completed=True,frames=3,steps=2,uncompressed_bytes=20,
                trace_sha256='same',initial_state_sha256='same',config_sha256='same'))
            save(dest/'rng_initial.json',{'seed':int(command[3])})
            return 0.1
        ns['run']=fake_run
        execute(codes[1],ns);execute(codes[2],ns)
        assert ns['state']['status']=='ready_to_evaluate'
        execute(codes[3],ns)
        assert ns['state']['status']=='trace_complete_pending_recovery'
        assert len(ns['state']['matches'])==8 and len(ns['state']['reproducibility'])==4
        assert all(p['matched'] for p in ns['state']['reproducibility'])
        # 再実行拒否と、別runで2戦目のtrace差を見逃さず停止すること。
        reject(execute,codes[3],ns)
        original_out=ns['OUT']
        ns['OUT']=tmp/'mismatch';ns['OUT'].mkdir()
        ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
        def mismatch(command,logfile,**kwargs):
            result=fake_run(command,logfile,**kwargs)
            dest=Path(command[2])
            if dest.name.endswith('_1'):
                p=dest/'trace_manifest.json';d=json.loads(p.read_text());d['trace_sha256']='different';save(p,d)
            return result
        ns['run']=mismatch
        reject(execute,codes[3],ns)
        assert ns['state']['status']=='reproducibility_failed' and len(ns['state']['matches'])==2
        assert ns['state']['error_matches']==0 and ns['state']['active_match'] is None
        ns['OUT']=tmp/'failed';ns['OUT'].mkdir()
        ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
        def failure(command,logfile,**kwargs):
            if Path(command[2]).name.endswith('_1'):raise RuntimeError('fixture failure')
            return fake_run(command,logfile,**kwargs)
        ns['run']=failure;reject(execute,codes[3],ns)
        assert ns['state']['status']=='failed' and len(ns['state']['matches'])==1 and ns['state']['error_matches']==1
        assert json.loads((ns['OUT']/'summary.json').read_text())['matches']==ns['state']['matches']
        ns['OUT']=tmp/'budget';ns['OUT'].mkdir()
        ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
        ns['DEADLINE']=time.monotonic()+1;reject(execute,codes[3],ns)
        assert not ns['state']['matches'] and ns['state']['error_matches']==0
    for code in codes:ast.parse(code)
    print('PASS: real gzip trace/UUID normalization/RNG preservation/caps, four-cell fixture, 8-match grid, divergence/error/budget gates; no simulator or torch executed')


if __name__=='__main__':main()
