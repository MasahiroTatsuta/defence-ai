"""固定18戦・モデル投影・回収ゲートのstdlib/stub検査。native実行なし。"""
import ast,copy,gzip,hashlib,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
from pool_data import read,save,sha,blocks,jobs,materialize,certificate,selected_checkpoint,verify_binding,validate_job
from build_notebooks import inherited_helpers
from audit import verify_stream
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
class Tests(unittest.TestCase):
 def test_fixed_schedule_and_helpers(self):
    spec=read(HERE/'campaign.json');binding=spec['cpu_binding'];verify_binding(binding)
    expected=blocks(ROOT/'experiments/2026-10-16_pool-and-training-plan/cards.csv','T1','trained_weight_diagnostic')
    self.assertEqual([g for j in spec['jobs'] for g in j['blocks']],expected)
    self.assertEqual([sum(map(len,j['blocks'])) for j in spec['jobs']],[3,6,6,3])
    for job in spec['jobs']:
      validate_job(job);nb=read(ROOT/job['notebook']);self.assertEqual(len(nb['cells']),4);self.assertEqual(nb['metadata']['kernelspec']['name'],'python3')
      tree=ast.parse(nb['cells'][0]['source']);values={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('SPEC','JOB','HELPER_FILES','RECOVERY_GATES')}
      self.assertEqual(values['SPEC'],spec);self.assertEqual(values['JOB'],job);self.assertEqual(values['RECOVERY_GATES'],{})
      for name,source in values['HELPER_FILES'].items():self.assertEqual(hashlib.sha256(source.encode()).hexdigest(),spec['helpers_sha256'][name]);ast.parse(source)
      for cell in nb['cells']:ast.parse(cell['source'])
 def test_manifest_and_model_certificates(self):
    spec=read(HERE/'campaign.json');b=spec['cpu_binding'];build=read(HERE/'build_manifest.json')
    self.assertEqual(sha(HERE/'campaign.json'),build['campaign_sha256'])
    for arm,item in b['trained'].items():
      p=ROOT/read(ROOT/'experiments/2026-10-17_gpu-main-recovery/weights_manifest.json')[arm]['certificate']
      got=certificate(p,arm,dict(initial_weight_sha256=b['c0_members']['model.pth']),b['plan_verification_sha256'],b['c0_members'])
      self.assertEqual(got['checkpoint'],item['checkpoint']);self.assertEqual(read(p),item['certificate'])
      with self.assertRaises(ValueError):certificate(p,'B' if arm=='A' else 'A',dict(initial_weight_sha256=b['c0_members']['model.pth']),b['plan_verification_sha256'],b['c0_members'])
    bad=copy.deepcopy(b);bad['trained']['A']['checkpoint']['sha256']='0'*64
    with self.assertRaises(ValueError):verify_binding(bad)
 def test_projection_only_model_changes_and_fixed_opponent(self):
    with tempfile.TemporaryDirectory() as tmp:
      root=Path(tmp);base=root/'base';base.mkdir();(base/'FinalL50').mkdir()
      for name,value in {'__init__.py':b'source','model.pth':b'c0','checkpoint.json':b'oldmetadata','model_config.json':b'config'}.items():(base/'FinalL50'/name).write_bytes(value)
      for name in ('src','Agents','H4','common'):(base/name).mkdir()
      (base/'validate.py').write_text('')
      weight=root/'A.pth';weight.write_bytes(b'newA');b=dict(c0_members={p.name:sha(p) for p in (base/'FinalL50').iterdir()},trained={'A':dict(checkpoint=dict(sha256=sha(weight)))})
      for variant in ('C0','A'):
        work=root/variant;work.mkdir()
        with patch('pool_data.selected_checkpoint',return_value=weight):project=materialize(base,work,dict(variant=variant),b)
        self.assertEqual(project['PoolOpponent'],b['c0_members']);expected=dict(b['c0_members'])
        if variant=='A':
          expected['model.pth']=sha(weight);expected['checkpoint.json']=sha(work/'PoolFocal/checkpoint.json')
        self.assertEqual(project['PoolFocal'],expected)
      (base/'FinalL50/__init__.py').write_text('tampered');work=root/'bad';work.mkdir()
      with self.assertRaises(ValueError):materialize(base,work,dict(variant='C0'),b)
 def test_remote_certificate_and_checkpoint_tamper(self):
    with tempfile.TemporaryDirectory() as tmp:
      p=Path(tmp);cert=p/'candidate_certificate.json';weight=p/'model.pth';weight.write_bytes(b'weight');save(cert,dict(checkpoint='model.pth'))
      item=dict(certificate=read(cert),certificate_sha256=sha(cert),checkpoint=dict(sha256=sha(weight)))
      stub=types.ModuleType('artifacts');stub.find_inputs=lambda *args:[cert]
      with patch.dict(sys.modules,artifacts=stub):
        self.assertEqual(selected_checkpoint(item),weight.resolve())
        weight.write_bytes(b'changed')
        with self.assertRaises(ValueError):selected_checkpoint(item)
        save(cert,dict(checkpoint='../outside'))
        with self.assertRaises(ValueError):selected_checkpoint(item)
 def test_actual_zip_factory_accepts_bound_A_B_metadata(self):
    import json,zipfile
    with zipfile.ZipFile(ROOT/'submissions/learner50_20261014_candidate.zip') as z:tree=ast.parse(z.read('__init__.py').decode())
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='getUserPolicy')
    compiled=compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'#actual-submitted-getUserPolicy','exec')
    mod=types.ModuleType('fixture.R8ContestTorchNNSampleForHandyRL');mod.R8ContestTorchNNSampleForHandyRL=object
    parent=types.ModuleType('fixture');parent.__path__=[]
    with tempfile.TemporaryDirectory() as tmp,patch.dict(sys.modules,{'fixture':parent,'fixture.R8ContestTorchNNSampleForHandyRL':mod}):
      here=Path(tmp);(here/'model_config.json').write_text('{}');weight=here/'model.pth'
      made=[]
      def factory(*args):made.append(args);return types.SimpleNamespace()
      ns=dict(__package__='fixture',HERE=here,json=json,hashlib=hashlib,torch=types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda:False),set_num_threads=lambda n:None),CpuPolicy=factory,getActionDistributionClass=object,StaticMaskScope=lambda *a:None)
      ns['torch'].nn=types.SimpleNamespace(functional=object());ns['torch'].Tensor=object
      exec(compiled,ns)
      for arm in ('A','B'):
        weight.write_bytes(('mock '+arm).encode());save(here/'checkpoint.json',dict(sha256=sha(weight)))
        ns['getUserPolicy']();self.assertEqual(made[-1][2],str(weight))
        save(here/'checkpoint.json',dict(sha256='0'*64))
        with self.assertRaises(ValueError):ns['getUserPolicy']()
 def test_nested_inventory_is_not_omitted(self):
    source=(HERE/'recover.py').read_text()
    self.assertNotIn("p.name!='inventory.json'",source)
    with tempfile.TemporaryDirectory() as tmp:
      root=Path(tmp);(root/'files/run').mkdir(parents=True);(root/'files/run/inventory.json').write_text('{}');(root/'inventory.json').write_text('{}')
      inventory={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p!=root/'inventory.json'}
      self.assertEqual(inventory,{'files/run/inventory.json'})
 def test_incomplete_reordered_duplicate_cards_fail(self):
    job=read(HERE/'campaign.json')['jobs'][0]
    for groups in ([job['blocks'][0][:-1]], [list(reversed(job['blocks'][0]))], [job['blocks'][0],job['blocks'][0]]):
      bad=copy.deepcopy(job);bad['blocks']=groups
      with self.assertRaises(ValueError):validate_job(bad)
 def test_stream_tamper_or_missing_records_fail(self):
    with tempfile.TemporaryDirectory() as tmp:
      p=Path(tmp)/'rows.gz';raw=b'{"x":1}\n'
      with gzip.open(p,'wb') as f:f.write(raw)
      pin=hashlib.sha256(raw).hexdigest();verify_stream(p,1,len(raw),pin)
      with self.assertRaises(ValueError):verify_stream(p,2,len(raw),pin)
      with self.assertRaises(ValueError):verify_stream(p,1,len(raw),'0'*64)
 def test_actual_result_checker_rejects_failure_time_memory(self):
    import json
    source=inherited_helpers()['check_result.py'];ns={'__name__':'test_checker'};exec(source,ns)
    prior=next((ROOT/'experiments/2026-10-17_pool-runtime-retry4/job01/recovered/files').glob('*'))
    origin=next((prior/'run/matches').iterdir());m=read(origin/'metrics.json');r=read(origin/'0/validation_results.json');card=read(origin/'card.json')
    with tempfile.TemporaryDirectory() as tmp:
      p=Path(tmp);(p/'0').mkdir();(p/'match.log').write_text('');save(p/'0/validation_results.json',r);save(p/'metrics.json',m)
      ns['check_result'](p,card)
      for mutate in (lambda x:x['team_action_seconds']['Red'].__setitem__(0,3.0),lambda x:x.__setitem__('peak_rss_bytes',int(7.5*1024**3)),lambda x:x.__setitem__('includes_first_model_load',False)):
        bad=copy.deepcopy(m);mutate(bad);save(p/'metrics.json',bad)
        with self.assertRaises((AssertionError,ValueError)):ns['check_result'](p,card)
      save(p/'metrics.json',m);(p/'match.log').write_text('TimeOut')
      with self.assertRaises(ValueError):ns['check_result'](p,card)
if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests);result=unittest.TextTestRunner(verbosity=2).run(suite)
 if not result.wasSuccessful():raise SystemExit(1)
 save(HERE/'verification.json',dict(status='passed',test_groups=result.testsRun,build_manifest_sha256=sha(HERE/'build_manifest.json'),native_runs=0,model_loads=0))
