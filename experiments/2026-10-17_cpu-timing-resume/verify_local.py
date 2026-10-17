"""stdlib/stubのみ。実callbackとfactory、全セル/残カード/時計区間を検査。"""
import ast,copy,hashlib,json,random,sys,tempfile,types,unittest,zipfile
from pathlib import Path
from pool_data import read,save,sha,verify_binding
from timing_components import components,union_seconds,instrument_stream
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OLD=ROOT/'experiments/2026-10-17_cpu-trained-smoke-retry1'
class Tests(unittest.TestCase):
 def test_source_and_four_cells(self):
  spec=read(HERE/'campaign.json');build=read(HERE/'build_manifest.json');self.assertEqual(sha(HERE/'campaign.json'),build['campaign_sha256'])
  for job in spec['jobs']:
   nb=read(ROOT/job['notebook']);self.assertEqual(len(nb['cells']),4);self.assertEqual(nb['metadata']['kernelspec']['name'],'python3')
   for c in nb['cells']:ast.parse(c['source'])
   tree=ast.parse(nb['cells'][0]['source']);values={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('SPEC','JOB','HELPER_FILES')}
   self.assertEqual(values['SPEC'],spec);self.assertEqual(values['JOB'],job)
   for name,code in values['HELPER_FILES'].items():ast.parse(code);self.assertEqual(hashlib.sha256(code.encode()).hexdigest(),spec['helpers_sha256'][name])
   self.assertIn("stage_started_utc=SPEC['original_stage_started_utc']",nb['cells'][0]['source'])
 def test_exact_unstarted_cards_and_unchanged_execution(self):
  s=read(HERE/'campaign.json');failed=read(ROOT/'experiments/2026-10-17_cpu-trained-smoke-recovery/job03_failure_audit.json')
  self.assertEqual(s['jobs'][1]['blocks'],[failed['unstarted_cards']]);self.assertEqual(s['original_eighteen_matches_added'],3)
  for name in ('pool_worker.py','compare_cpu.py','check_block.py','pool_data.py','legacy_check_output.py'):
   old='check_output.py' if name=='legacy_check_output.py' else name
   self.assertEqual(sha(HERE/name),sha(OLD/old))
 def test_fixed_binding_and_native_canonical_encoding(self):
  s=read(HERE/'campaign.json');verify_binding(s['cpu_binding']);self.assertEqual(s['cpu_binding'],read(OLD/'cpu_binding.json'))
  gate=s['previous_first_gate'];native=Path(gate['run_root'])/'cpu_binding.json'
  self.assertEqual(sha(native),s['previous_binding_file_sha256']);self.assertEqual(read(native),s['cpu_binding'])
  self.assertNotEqual(sha(native),sha(OLD/'cpu_binding.json'))
 def test_pair_is_C0_not_eighteen_success_retry(self):
  s=read(HERE/'campaign.json');a,b=s['jobs'][0]['blocks'][0]
  self.assertEqual((a['seed'],b['seed']),(26101801,26101801));self.assertEqual((a['variant'],b['variant']),('C0','C0'));self.assertEqual(a['opponent'],'FrozenL50');self.assertEqual(a['color'],'Blue')
  self.assertTrue(s['original_274_kept_failed']);self.assertFalse(s['original_failed_cards_retried_for_success'])
 def test_interval_union_detects_nested_double_counting(self):
  x=lambda a,b:dict(start=a,end=b)
  self.assertEqual(union_seconds([x(0,3),x(1,2),x(2,4),x(5,6)]),5)
  self.assertEqual(union_seconds([]),0)
  for value in [x(2,1),x(float('nan'),1),x(0,float('inf'))]:
   with self.assertRaises(ValueError):union_seconds([value])
  self.assertFalse(components(3.,0,0,0,0,0,0)['under_unchanged_three_seconds'])
 def test_stream_wrapper_preserves_payload_and_rng(self):
  values=[];obj=types.SimpleNamespace(path=Path('sample.gz'),write=lambda row:values.append(row) or 7)
  state=random.getstate();instrument_stream(obj);row={'x':1};self.assertEqual(obj.write(row),7);self.assertIs(values[0],row);self.assertEqual(random.getstate(),state);self.assertEqual(len(obj.profile_intervals),1)
 def test_actual_native_wrappers_call_original_once(self):
  source=ast.parse((HERE/'native_hooks_profile.py').read_text());cls=next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name=='NativeHooks');profile=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='profile_original')
  import time
  ns={'time':time};exec(compile(ast.fix_missing_locations(ast.Module(body=[profile],type_ignores=[])),'#actual-profile-original','exec'),ns)
  for label in ('observed','deployed','controlled'):
   agent=types.SimpleNamespace(getFullName=lambda:'RedF1',parents={0:types.SimpleNamespace(getTeam=lambda:'Red')},commands={'x':1})
   count=[];payload={};original=lambda *a:count.append(a) or payload
   hook=types.SimpleNamespace(raw={},native_seconds={'Red':0.,'Blue':0.},profile_phase='reset',profile_callback_intervals=[],profile_original_intervals=[],
       observe=lambda *a:None,before_deploy=lambda *a:None,after_deploy=lambda *a:None,common=types.SimpleNamespace(write=lambda *a:None))
   hook.profile_original=types.MethodType(ns['profile_original'],hook)
   agent.manager=types.SimpleNamespace(getElapsedTime=lambda:0.)
   fn=next(n for n in ast.walk(cls) if isinstance(n,ast.FunctionDef) and n.name==label)
   ctx={'self':hook,'time':time,'observe':original,'deploy':original,'control':original,'kind':'L50','native':lambda x:x}
   exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'#actual-native-wrapper','exec'),ctx)
   state=random.getstate();args=(agent,0) if label=='deployed' else (agent,);self.assertIs(ctx[label](*args),payload)
   self.assertEqual(len(count),1);self.assertEqual(random.getstate(),state);self.assertEqual(len(hook.profile_callback_intervals),1);self.assertEqual(len(hook.profile_original_intervals),1)
 def test_actual_zip_factory_accepts_matching_metadata(self):
  # 元提出factoryの実体を、ML/nativeだけstubにしてハッシュ検査する。
  oldtree=ast.parse((OLD/'verify_local.py').read_text());method=next(n for n in ast.walk(oldtree) if isinstance(n,ast.FunctionDef) and n.name=='test_actual_zip_factory_accepts_bound_A_B_metadata')
  ctx=dict(ROOT=ROOT,Path=Path,ast=ast,json=json,hashlib=hashlib,types=types,tempfile=tempfile,sha=sha,save=save)
  from unittest.mock import patch
  ctx['patch']=patch;ctx['sys']=sys
  exec(compile(ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[])),'#actual-zip-factory-regression','exec'),ctx);ctx[method.name](self)
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
 if not result.wasSuccessful():raise SystemExit(1)
 save(HERE/'verification.json',dict(status='passed',test_groups=result.testsRun,build_manifest_sha256=sha(HERE/'build_manifest.json'),native_runs=0,local_model_loads=0))
