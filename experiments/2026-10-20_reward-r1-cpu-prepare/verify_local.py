"""stdlib/AST/byteだけの準備検査。モデル/native/Rayの起動なし。"""
import ast
import copy
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import prepare
import audit
from cold_gate import verify

HERE=prepare.HERE; ROOT=prepare.ROOT
sys.path.insert(0,str(HERE/'runtime'))
import projection
import run_cpu


class PreparedTests(unittest.TestCase):
    def metrics(self):
        return dict(model_warmup=False,includes_first_model_load=True,cpu_affinity=[0,1,2,3],
            card=dict(color='Blue',opponent='H4'),factory_seconds_by_package={'PoolFocal':[.2],'H4':[.1]},
            team_action_seconds={'Blue':[1.,.1],'Red':[.5,.2]},peak_rss_bytes=800000000,
            conservative_team_seconds={'Blue':[4.389191750],'Red':[5.]})

    def test_cold_factory_budget_separate_from_legacy_overlap(self):
        result=verify(self.metrics())
        self.assertAlmostEqual(result['teams']['Blue']['cold_first_seconds'],1.2)
        self.assertFalse(result['legacy_upper_used_for_acceptance'])

    def test_factory_plus_first_at_limit_is_rejected(self):
        m=self.metrics();m['factory_seconds_by_package']['PoolFocal']=[2.]
        with self.assertRaises(ValueError): verify(m)

    def test_opponent_factory_and_benchmark_are_also_checked(self):
        for opponent,package in [('H4','H4'),('C0','PoolOpponent'),('A25','PoolOpponent'),('B26','PoolOpponent'),('BenchMark','Agents.BenchMark')]:
            m=self.metrics();m['card']['opponent']=opponent
            m['factory_seconds_by_package']={'PoolFocal':[.1],package:[2.5]}
            with self.assertRaises(ValueError):verify(m)

    def test_missing_duplicate_nan_limit_and_warmup_fail(self):
        for change in [lambda m:m.update(model_warmup=True),lambda m:m.update(cpu_affinity=[0,1]),
            lambda m:m.update(peak_rss_bytes=int(7.5*1024**3)),
            lambda m:m['factory_seconds_by_package'].update(PoolFocal=[]),
            lambda m:m['factory_seconds_by_package'].update(PoolFocal=[.1,.2]),
            lambda m:m['team_action_seconds'].update(Blue=[float('nan')]),
            lambda m:m['team_action_seconds'].update(Blue=[3.])]:
            m=self.metrics();change(m)
            with self.assertRaises(ValueError):verify(m)

    def test_original_performance_cards_and_seed_units_unchanged(self):
        rows=prepare.read(HERE/'cards.json'); self.assertEqual(len(rows),1794)
        original=list(csv.DictReader((prepare.PLAN/'cards.csv').open(newline='')))
        for actual,old in zip(rows[24:],original):
            self.assertEqual({k:str(actual[k]) for k in old},old)
        self.assertEqual(len({r['seed'] for r in rows if r['stage']=='exploration'}),20)
        self.assertEqual(len({r['seed'] for r in rows if r['stage']=='confirmation'}),50)
        smoke=rows[:24]
        self.assertEqual({r['seed'] for r in smoke},{26110101})
        self.assertEqual(len({(r['opponent'],r['color'],r['variant']) for r in smoke}),24)
        self.assertEqual({r['variant'] for r in smoke},{'C0','R0','R1'})

    def test_only_first_triple_is_execution_connected(self):
        jobs=prepare.read(HERE/'jobs.json')
        self.assertEqual([j['id'] for j in jobs if j['execution_connected']],['cpu_smoke_001'])
        self.assertEqual(sum(len(g) for j in jobs for g in j['blocks']),1794)
        self.assertLessEqual(sum(j['output_lease_bytes'] for j in jobs),5*1024**3)
        self.assertEqual(jobs[0]['requires'],[])
        self.assertTrue(all(j['requires'] for j in jobs if j['phase']=='cpu_smoke' and j['job']>1))
        self.assertIn('budget_feasible',next(j for j in jobs if j['phase']=='exploration_primary')['stage_prerequisites'])

    def test_runner_fails_closed_for_later_jobs_without_native_start(self):
        with patch.object(sys,'platform','linux'):
            with self.assertRaises(ValueError): run_cpu.run_job('/unused','/unused',{},dict(id='exploration_primary_001',requires=[]),0)
        if sys.platform!='linux':
            with self.assertRaises(RuntimeError):run_cpu.run_job('/unused','/unused',{},dict(id='cpu_smoke_001',requires=[]),0)

    def test_factory_wrapper_calls_original_once_and_preserves_args(self):
        tree=ast.parse((HERE/'runtime/pool_worker.py').read_text())
        function=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='measured_factory')
        calls=[]; sentinel=object(); clock=iter([10.,10.125])
        ns=dict(factory=lambda *a,**k:(calls.append((a,k)),sentinel)[1],adapter=False,package='PoolFocal',
            construction=[0.],factory_seconds={},time=type('Clock',(),dict(perf_counter=lambda:next(clock))))
        exec(compile(ast.Module(body=[function],type_ignores=[]),'actual factory wrapper','exec'),ns)
        self.assertIs(ns['measured_factory']('argument',example=42),sentinel)
        self.assertEqual(calls,[(('argument',),{'example':42})])
        self.assertEqual(ns['factory_seconds'],{'PoolFocal':[.125]})

    def test_opponent_projection_uses_heldout_weight(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'base';(base/'FinalL50').mkdir(parents=True)
            original={'__init__.py':b'# fixture only','model.pth':b'never deserialized C0','checkpoint.json':b'{}'}
            for n,b in original.items():(base/'FinalL50'/n).write_bytes(b)
            for n in ('src','Agents','H4','common'):(base/n).mkdir()
            (base/'validate.py').write_text('# fixture')
            def pins(d):return {n:hashlib.sha256(b).hexdigest() for n,b in d.items()}
            binding=dict(c0_members=pins(original),packages={'C0':dict(members=pins(original))})
            weights={}
            for label in ('R1','A25'):
                d=dict(original);d['model.pth']=label.encode();d['checkpoint.json']=json.dumps({'sha256':hashlib.sha256(d['model.pth']).hexdigest()}).encode()
                f=root/(label+'.pth');f.write_bytes(d['model.pth']);weights[label]=f
                binding['packages'][label]=dict(label=label,members=pins(d),checkpoint_json=d['checkpoint.json'].decode())
            work=root/'work';work.mkdir()
            with patch.object(projection,'checkpoint',side_effect=lambda x:weights[x['label']]):
                result=projection.materialize(base,work,dict(variant='R1',opponent='A25'),binding)
            self.assertEqual(result['PoolFocal'],binding['packages']['R1']['members'])
            self.assertEqual(result['PoolOpponent'],binding['packages']['A25']['members'])
            self.assertEqual((work/'PoolFocal/__init__.py').read_bytes(),original['__init__.py'])

    def test_isolated_runtime_bootstrap_imports_no_ml(self):
        source="import sys;sys.path.insert(0,sys.argv[1]);import run_cpu,projection,cold_gate;assert not ({'torch','numpy','ray','ASRCAISim1'} & set(sys.modules))"
        run=subprocess.run([sys.executable,'-I','-B','-c',source,str(HERE/'runtime')],capture_output=True,text=True,timeout=15)
        self.assertEqual(run.returncode,0,run.stderr)

    def test_all_pins_and_python310_cells(self):
        spec=prepare.read(HERE/'campaign.json');manifest=prepare.read(HERE/'build_manifest.json')
        self.assertEqual(prepare.sha(HERE/'campaign.json'),manifest['campaign_sha256'])
        for name,pin in manifest['sources_sha256'].items():self.assertEqual(prepare.sha(HERE/name),pin)
        for name,key in [('binding.json','binding_sha256'),('weights_manifest.json','weights_manifest_sha256'),('cards.json','cards_sha256'),('jobs.json','jobs_sha256')]:
            self.assertEqual(prepare.sha(HERE/name),manifest[key])
        for n,pin in spec['helpers_sha256'].items():
            self.assertEqual(prepare.sha(HERE/'runtime'/n),pin)
            ast.parse((HERE/'runtime'/n).read_text(),feature_version=(3,10))
        nb=prepare.read(ROOT/spec['jobs'][0]['notebook'])
        self.assertEqual(len(nb['cells']),4)
        self.assertEqual(prepare.sha(ROOT/spec['jobs'][0]['notebook']),manifest['notebook_sha256'])
        for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
        worker=(HERE/'runtime/pool_worker.py').read_text()
        self.assertIn("'--time-out','3.0'",worker);self.assertIn("'--memory-limit','7.5'",worker)
        self.assertIn("timeout=1800",(HERE/'runtime/run_cpu.py').read_text())
        self.assertFalse({'torch','numpy','ray','ASRCAISim1'} & set(sys.modules))

    def test_checkpoint_copies_and_all_other_members_are_bound(self):
        binding=prepare.read(HERE/'binding.json');base=binding['c0_members']
        for label,item in binding['packages'].items():
            self.assertEqual(set(item['members']),set(base))
            for n,pin in base.items():
                if n not in ('model.pth','checkpoint.json'):self.assertEqual(item['members'][n],pin)
        weights=prepare.read(HERE/'weights_manifest.json')
        for a,epoch in [('R0',30),('R1',22)]:
            self.assertEqual(binding['packages'][a]['certificate']['epoch'],epoch)
            self.assertEqual(prepare.sha(ROOT/weights[a]['path']),weights[a]['sha256'])

    def test_inventory_rejects_corruption_and_added_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'raw').write_bytes(b'original')
            prepare.save(root/'inventory.json',{'raw':dict(bytes=8,sha256=prepare.sha(root/'raw'))})
            audit.inventory(root,'inventory.json',{'inventory.json'})
            (root/'raw').write_bytes(b'changed!')
            with self.assertRaises(ValueError):audit.inventory(root,'inventory.json',{'inventory.json'})
            (root/'raw').write_bytes(b'original');(root/'extra').write_bytes(b'x')
            with self.assertRaises(ValueError):audit.inventory(root,'inventory.json',{'inventory.json'})


if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(PreparedTests))
    if not result.wasSuccessful():sys.exit(1)
    prepare.save(HERE/'verification.json',dict(status='passed',tests=result.testsRun,build_manifest_sha256=prepare.sha(HERE/'build_manifest.json'),
        native_runs=0,api_posts=0,local_model_loads=0,scope='stdlib/AST/isolated imports, fixed cards, projection, cold boundary and stage guards; native timing unmeasured'))
