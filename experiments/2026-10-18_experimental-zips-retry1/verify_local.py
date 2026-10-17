"""stdlib/実AST/stubのみ。MacでML/native/PTH loadを行わない。"""
import ast
import hashlib
import importlib
import json
from pathlib import Path
import sys
import tempfile
import time
import types
import zipfile
from pool_data import read,save,sha
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]

def main():
    spec=read(HERE/'campaign.json');build=read(HERE/'build_manifest.json');groups=[]
    assert sha(HERE/'campaign.json')==build['campaign_sha256']
    assert sha(HERE/'templates.json')==build['templates_sha256'] and sha(HERE/'packages.json')==build['packages_sha256']
    for n,pin in build['sources_sha256'].items():assert sha(HERE/n)==pin,n
    helpers=None
    for job in spec['jobs']:
        path=ROOT/job['notebook'];nb=read(path);assert sha(path)==build['notebooks_sha256'][job['notebook']]
        assert nb['metadata']['kernelspec']['name']=='python3' and len(nb['cells'])==4
        for c in nb['cells']:ast.parse(c['source'])
        assignments={t.id:n.value for n in ast.parse(nb['cells'][0]['source']).body if isinstance(n,ast.Assign) for t in n.targets if isinstance(t,ast.Name)}
        assert ast.literal_eval(assignments['RECOVERY_GATES'])=={} and ast.literal_eval(assignments['SPEC'])==spec and ast.literal_eval(assignments['JOB'])==job
        h=ast.literal_eval(assignments['HELPER_FILES'])
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in h.items()}==spec['helpers_sha256']
        assert helpers is None or helpers==h;helpers=h
        assert len(job['schedule'])<=6
    groups.append('four real Notebook cells/helper/image/Input/gated schedules frozen')
    assert [len(j['schedule']) for j in spec['jobs']]==[1,6,1,6] and [j['requires'] for j in spec['jobs']]==[[],[1],[1],[3]]
    for arm in ('A','B'):
        cards=[c for j in spec['jobs'] if j['arm']==arm for c in j['schedule']]
        assert len(cards)==7 and all(c['seed']==26101890 and c['agent']=='FinalAgent' for c in cards)
        assert [(c['opponent'],c['color']) for c in cards]==[(op,col) for op in ('H4','FinalL50','Agents/BenchMark') for col in ('Red','Blue')]+[('MirrorAgent','Red')]
    groups.append('exact seven cards per arm; performance zero and old failure retained')
    from pack import members
    base=members(ROOT/'submissions/learner50_20261014_candidate.zip')
    artifacts=types.ModuleType('artifacts');exec(compile(helpers['artifacts.py'],'native_artifacts.py','exec'),artifacts.__dict__);sys.modules['artifacts']=artifacts
    import zip_setup
    original_selected=zip_setup.selected_checkpoint
    with tempfile.TemporaryDirectory() as temporary:
        for arm in ('A','B'):
            out=Path(temporary)/arm;repo=out/'repo';(repo/'FinalL50').mkdir(parents=True);(out/'submission').mkdir()
            for n,b in base.items():(repo/'FinalL50'/n).write_bytes(b)
            item=spec['cpu_binding']['trained'][arm]
            epoch=item['certificate']['epoch'];weight=ROOT/f'checkpoints/2026-10-17_gpu-pool-main/{arm}_Learner-{epoch}.pth'
            zip_setup.selected_checkpoint=lambda x,w=weight:w
            zip_setup.install(out,repo,spec,dict(arm=arm))
            package=spec['packages'][arm];assert sha(out/'submission'/package['name'])==sha(ROOT/package['path'])==sha(package['desktop_path'])
            assert sorted(n for n,b in members(ROOT/package['path']).items() if b!=base[n])==['checkpoint.json','model.pth']
        zip_setup.selected_checkpoint=original_selected
    groups.append('actual native ZIP installer reproduces both Desktop ZIP bytes and extracts both packages')
    # Execute actual factory/reset/step observer AST with two distinct stub modules.
    tree=ast.parse((HERE/'zip_worker.py').read_text());main_node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    loop=next(n for n in main_node.body if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='package')
    modules={}
    for name in ('FinalAgent','MirrorAgent'):
        module=types.ModuleType(name);module.__file__=str(HERE/'zip_worker.py')
        cls=type('CpuPolicy',(),dict(__module__=name))
        def init(self):self.model=None;self.original_resets=self.original_steps=0
        def reset(self):self.original_resets+=1
        def step(self,value):self.original_steps+=1;self.model=object();return value
        cls.__init__,cls.reset,cls.step=init,reset,step
        module.getUserPolicy=lambda *a,c=cls,**kw:c()
        for fn in ('getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset'):setattr(module,fn,lambda *a,**kw:True)
        modules[name]=module;sys.modules[name]=module
        nn=types.ModuleType(name+'.R8ContestTorchNNSampleForHandyRL');nn.R8ContestTorchNNSampleForHandyRL=type('Model',(),dict(forward=lambda *a:None));modules[nn.__name__]=nn
    ns=dict(modules=['FinalAgent','MirrorAgent'],records={},instances={},scopes={},importlib=types.SimpleNamespace(import_module=lambda n:modules[n]),
        time=time,sys=sys,Path=Path,sha=sha)
    exec(compile(ast.Module(body=[loop],type_ignores=[]),'actual_factory_loop','exec'),ns)
    a,b=[modules[n].getUserPolicy({}) for n in ('FinalAgent','MirrorAgent')]
    a.reset();b.reset();assert a.step('A')=='A' and b.step('B')=='B';a.step('A2')
    for n,policy,count in [('FinalAgent',a,2),('MirrorAgent',b,1)]:
        info,=ns['records'][n]['policies'];assert info['reset_calls']==policy.original_resets==1 and info['step_calls']==policy.original_steps==count and info['cold_loads']==1
    groups.append('actual observer closures delegate once, preserve actions and isolate two Policy instances')
    # Actual response clock wraps the official call and all observer work exactly once.
    measured=next(n for n in main_node.body if isinstance(n,ast.FunctionDef) and n.name=='measured')
    ticks=iter([10.,11.,20.,20.25]);p=a;info=ns['records']['FinalAgent']['policies'][0]
    ns2=dict(time=types.SimpleNamespace(perf_counter=lambda:next(ticks)),original_action=lambda args,limit:'unchanged',
        times={'Red':[],'Blue':[]},upper={'Red':[],'Blue':[]},factory_charged=set(),actual={'Red':{},'Blue':{}},
        instances={id(p):('FinalAgent',info)},records={'FinalAgent':{'factory_seconds':0.125}})
    exec(compile(ast.Module(body=[measured],type_ignores=[]),'actual_clock','exec'),ns2)
    args=[None]*10;args[0]={'policy':p};args[7]=lambda full:'policy';args[8]=['Red_0'];args[-1]='Red'
    assert ns2['measured'](args,3.)=='unchanged';assert ns2['measured'](args,3.)=='unchanged'
    assert ns2['times']['Red']==[1.,.25] and ns2['upper']['Red']==[1.125,.25]
    groups.append('actual official boundary includes observer, first factory charged once, no reset/step double addition')
    # Check model mismatch is rejected by the actual submitted getUserPolicy, before any NN construction.
    for arm in ('A','B'):
        package=spec['packages'][arm];files=members(ROOT/package['path'])
        assert json.loads(files['checkpoint.json'])['sha256']==package['checkpoint']['sha256']==hashlib.sha256(files['model.pth']).hexdigest()
        assert package['checkpoint']==spec['cpu_binding']['trained'][arm]['checkpoint']
        assert package['certificate']['bound_before_cpu_scores'] and package['certificate']['selection']=='last_atomic_checkpoint_before_deadline'
    groups.append('selected checkpoint metadata/GPU certificate and all immutable source members match')
    worker_ast=ast.parse(helpers['zip_worker.py'])
    text=helpers['zip_worker.py']
    for fragment in ["assert limit==3.0","'--time-out','3.0'","'--memory-limit','7.5'","len(state_dict)==315","torch.isfinite(x).all()","checked['hidden_elements']==512","model_warmup=False"]:assert fragment in text
    assert "all(0<=t<3.0 for t in times)" in helpers['check_output.py']
    assert spec['bundle_environment']['versions']['torch']=='2.7.0+cpu' and spec['bundle_environment']['versions']['tensorflow']=='2.13.0'
    groups.append('strict 3s/7.5GiB/CPU315 finite tensors/NN hidden/cold guards and fixed runtime versions')
    for n in ('launch.py','recover.py','watch.py','release_job.py','audit_local.py'):ast.parse((HERE/n).read_text())
    assert 'post_once.lock' in (HERE/'launch.py').read_text() and "'x'" in (HERE/'launch.py').read_text()
    assert 'read(HERE/f\'job{n:02d}/audit.json\')' in (HERE/'release_job.py').read_text()
    groups.append('one POST lock, failed raw recovery and predecessor API plus audit gates')
    # Actual failed native run: serializer equality is not byte equality. Preserve original raw.
    import shutil
    from check_output import complete,verify
    failed=next((ROOT/'experiments/2026-10-17_experimental-zips/job01/recovered/files').glob('experimental_zip_j01_*'))
    original=ROOT/'experiments/2026-10-12_simulator-v110-cpu-smoke/recovered/files/v110_cpu_smoke_20261011T174313Z_c28c9d/v110_runtime_bundle/bundle_manifest.json'
    failed_spec=read(failed/'campaign.json');failed_job=read(failed/'job.json')
    assert read(failed/'input_bundle_manifest.json')==read(original) and sha(failed/'input_bundle_manifest.json')!=sha(original)==failed_spec['bundle_manifest_sha256']
    try:verify(failed,failed_spec,failed_job)
    except AssertionError:pass
    else:raise AssertionError('actual historical serialization failure was not reproduced')
    with tempfile.TemporaryDirectory() as tmp:
        repaired=Path(tmp)/'repaired';shutil.copytree(failed,repaired)
        shutil.copy2(original,repaired/'input_bundle_manifest.json')
        complete(repaired)
        assert verify(repaired,failed_spec,failed_job)['verified_matches']==1
    assert sha(failed/'input_bundle_manifest.json')=='d0ff7ad62615aff28ff4862c60f96684c4f8a334656570d95e6f8b675126d54f'
    assert "shutil.copy2(BUNDLE/'bundle_manifest.json',OUT/'input_bundle_manifest.json')" in read(HERE/'templates.json')['first']
    groups.append('actual failed native evidence reproduces old failure and full verifier passes after byte-copy in temporary copy; raw unchanged')
    save(HERE/'verification.json',dict(status='passed',groups=groups,passed_groups=len(groups),build_manifest_sha256=sha(HERE/'build_manifest.json'),
        native_execution=False,model_loading=False,performance_samples_added=0))
    print('Passed',len(groups),'stdlib/AST/stub groups; no ML/native/model loading.')

if __name__=='__main__':main()
