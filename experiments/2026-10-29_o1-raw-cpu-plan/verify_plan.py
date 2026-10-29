"""三方式の固定N、誤回収拒否、実ZIP限定変更を標準ライブラリで検査。native保証ではない。"""
import ast,copy,gzip,hashlib,json,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(HERE/'implementation'));sys.path.insert(1,str(HERE/'implementation/build/runtime'))
from contract import validate_card,native_only,expected_projection
from checks import check_case,comparison,check_job
from evaluate import evaluate,final_decision,student_upper
from evidence import encoded
import build,publish_candidates
from event_score_check import verify as verify_event_score
from official_raw_result import verify_result
from official_terminal_score import score_terminal

# Reuse the existing simulator-free evidence fixture, adapting only card/opponent identity.
namespace=dict(read=read,save=save,HERE=HERE,sha=sha,gzip=gzip,encoded=encoded,hashlib=hashlib,expected_projection=expected_projection)
tree=ast.parse((ROOT/'experiments/2026-10-23_rcap-first-cpu/verify_local.py').read_text())
for n in tree.body:
    if not isinstance(n,ast.FunctionDef) or n.name not in ('stream','fixture'):continue
    s=ast.get_source_segment((ROOT/'experiments/2026-10-23_rcap-first-cpu/verify_local.py').read_text(),n)
    s=s.replace("own='Red'","own=card['color']").replace("projection_sha256={'PoolFocal':plan['variants'][card['variant']],'PoolOpponent':read(HERE/'implementation/binding.json')['packages']['B26']['members']}","projection_sha256=expected_projection(card,plan,read(HERE/'implementation/binding.json'))")
    s=s.replace("factory_seconds_by_package={'PoolFocal':[.01],'PoolOpponent':[.01]}","factory_seconds_by_package={'PoolFocal':[.01],('H4' if card['opponent']=='H4' else 'Agents.BenchMark' if card['opponent']=='BenchMark' else 'PoolOpponent'):[.01]}")
    s=s.replace("policy_kind='L50'","policy_kind=('L50' if color==card['color'] or card['opponent'] in ('C0','A25','B26') else card['opponent'])")
    s=s.replace("for label,variant in [('PoolFocal',card['variant']),('PoolOpponent','F')]:","for label,variant in [('PoolFocal',card['variant'])]+([('PoolOpponent','F')] if 'PoolOpponent' in metric['projection_sha256'] else []):")
    s=s.replace("state=dict(time=0.)","state=dict(time=0.,fighters={color+'/'+str(i):dict(team=color,remaining_missiles=0 if i==4 else 4) for color in ('Red','Blue') for i in range(5)})").replace("state=dict(time=3.)","state=dict(time=3.,fighters={color+'/'+str(i):dict(team=color,remaining_missiles=0 if i==4 else 4) for color in ('Red','Blue') for i in range(5)})")
    exec(compile(s,'reused_synthetic_fixture','exec'),namespace)

class Tests(unittest.TestCase):
    def setUp(self):
        self.cards=read(HERE/'cards.json');self.jobs=read(HERE/'jobs.json');self.plan=read(HERE/'legacy_plan.json')
        self.plan.update(cards=self.cards,phase='resource',variants={a:copy.deepcopy(self.plan['variants']['F']) for a in ('R0','Ctrain','O1_raw')},agent_configs={a:copy.deepcopy(self.plan['agent_configs']['F']) for a in ('F','R0','Ctrain','O1_raw')})
    def test_fixed_counts_seed_color_blocks(self):
        self.assertEqual([sum(c['phase']==p for c in self.cards) for p in ('resource','exploration','confirmation')],[30,240,540])
        self.assertEqual(len({c['card_id'] for c in self.cards}),810)
        seeds={p:{c['seed'] for c in self.cards if c['phase']==p} for p in ('resource','exploration','confirmation')}
        self.assertFalse(seeds['exploration']&seeds['confirmation']);self.assertFalse(seeds['resource']&(seeds['exploration']|seeds['confirmation']))
        for j in self.jobs:
            self.assertLessEqual(len(j['cards']),12)
            pairs={}
            for c in j['cards']:pairs.setdefault(c['pair_id'],[]).append(c)
            for cs in pairs.values():
                self.assertEqual({c['variant'] for c in cs},{'R0','Ctrain','O1_raw'});self.assertEqual([c['position'] for c in cs],[1,2,3]);self.assertEqual(len({(c['seed'],c['color'],c['opponent']) for c in cs}),1)
            if j['first_full_block']:self.assertEqual(len(j['cards']),3)
            else:self.assertTrue(j['requires'])
    def test_unbound_card_refused(self):
        c=self.cards[0];validate_card(c,self.plan)
        for bad in [dict(c,seed=c['seed']+1),dict(c,variant='F'),dict(c,measurement='detail')]:
            with self.assertRaises(ValueError):validate_card(bad,self.plan)
    def test_three_arm_native_evidence_and_wrong_rng_cpu_missing_arm(self):
        for op in ('H4','C0','A25','B26','BenchMark'):
            indices=[i for i,c in enumerate(self.cards) if c['phase']=='resource' and c['opponent']==op and c['color']=='Red']
            with tempfile.TemporaryDirectory() as tmp,patch('checks.verify_build',return_value=self.plan):
                fake=Path(tmp)/'project';(fake/'implementation').mkdir(parents=True);save(fake/'implementation/plan.json',self.plan);save(fake/'implementation/binding.json',read(HERE/'implementation/binding.json'));namespace['HERE']=fake
                out=Path(tmp)/'cases';out.mkdir();paths=[namespace['fixture'](out,i) for i in indices];paths.sort(key=lambda p:('R0','Ctrain','O1_raw').index(read(p/'card.json')['variant']))
                self.assertEqual(comparison(paths)['status'],'passed')
                with self.assertRaises(ValueError):comparison(paths[:2])
                metric=read(paths[1]/'metrics.json')
                for key,val in [('initial_rng','different'),('cpu_affinity',[0,1])]:
                    bad=copy.deepcopy(metric);bad[key]=val;save(paths[1]/'metrics.json',bad)
                    with self.assertRaises(ValueError):comparison(paths)
                save(paths[1]/'metrics.json',metric)
                probe=read(paths[1]/'PoolFocal_config_probe.json');probe['calls'][0]['returned_configuration']['shotThresholdTable'][-1]=1.;save(paths[1]/'PoolFocal_config_probe.json',probe)
                with self.assertRaises(ValueError):comparison(paths)
    def rows(self,phase,stage,win=True):
        cards=[c for c in self.cards if c['phase']==phase and c['stage']==stage]
        return [dict(c,score=(.6+.001*(c['seed']%3)) if c['variant']=='O1_raw' and win else .4,verified=True,error=None,score_contract='official-raw-terminal-score-v1',raw_result_sha256='a'*64) for c in cards]
    def test_four_gates_and_missing_duplicate_failed_samples(self):
        reports=[]
        for ph in ('exploration','confirmation'):
            for stage in ('main','guard'):
                rows=self.rows(ph,stage);r=evaluate(rows,self.cards,'O1_raw',ph,stage);self.assertEqual(r['status'],'passed');reports.append(r)
                for bad in (rows[:-1],rows+[rows[0]],[dict(x,verified=False) for x in rows]):
                    with self.assertRaises(ValueError):evaluate(bad,self.cards,'O1_raw',ph,stage)
        self.assertTrue(final_decision(reports,'O1_raw').startswith('statistical_candidate'))
        with self.assertRaises(ValueError):final_decision(reports[:3],'O1_raw')
        self.assertEqual(evaluate(self.rows('exploration','main',False),self.cards,'O1_raw','exploration','main')['status'],'not_passed')
        # Both comparisons matter: O1_raw beating R0 while losing Ctrain cannot pass.
        rows=self.rows('exploration','main');rows=[dict(r,score=.9) if r['variant']=='Ctrain' else r for r in rows]
        self.assertEqual(evaluate(rows,self.cards,'O1_raw','exploration','main')['status'],'not_passed')
        self.assertAlmostEqual(student_upper(2.2281388519649385,10),.025,places=10)
    def test_publication_theta_metadata_only_and_wrong_checkpoint_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);main=root/'main';main.mkdir();arms={}
            for a in ('Ctrain','O1_raw'):
                f=main/(a+'.pth');f.write_bytes(('synthetic byte fixture '+a).encode());arms[a]=dict(checkpoint=f.name,checkpoint_sha256=sha(f),strict_cpu_load=True)
            save(main/'native_verification.json',dict(status='passed',mode='main',arms=arms))
            provenance=dict(native_verification_sha256=sha(main/'native_verification.json'),kernel_ref='synthetic_fixture_not_native')
            z=ROOT/'submissions/learnerr0_e30_20261028_ready.zip'
            report=publish_candidates.generate(z,main,root/'out',provenance)
            self.assertEqual(report['arms']['R0']['zip_sha256'],sha(z))
            for a in ('Ctrain','O1_raw'):
                before=report['arms']['R0']['members_sha256'];after=report['arms'][a]['members_sha256']
                self.assertEqual({n for n in before if before[n]!=after[n]},{'model.pth','checkpoint.json'})
                with zipfile.ZipFile(root/'out'/(a+'.zip')) as package:
                    self.assertEqual(json.loads(package.read('checkpoint.json'))['sha256'],hashlib.sha256(package.read('model.pth')).hexdigest())
            (main/'O1_raw.pth').write_bytes(b'tampered')
            with self.assertRaises(ValueError):publish_candidates.generate(z,main,root/'bad',provenance)
    def test_syntax_and_no_local_native(self):
        for p in HERE.rglob('*.py'):
            if '__pycache__' not in p.parts:ast.parse(p.read_bytes(),feature_version=(3,10))
        for c in (build.FIRST,build.SECOND,build.THIRD,build.FOURTH):ast.parse(c,feature_version=(3,10))
        with self.assertRaises(RuntimeError):native_only()
        self.assertFalse(any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))

    def raw_boundary(self):
        initial={t+'/'+str(i):dict(team=t,remaining_missiles=4 if i<4 else 0) for t in ('Red','Blue') for i in range(5)}
        final=copy.deepcopy(initial);final['Red/0']['remaining_missiles']-=1
        physical=[dict(kind='reset',state=dict(time=0.,fighters=initial)),dict(kind='step',state=dict(time=600.,fighters=final))]
        events=[dict(kind='Shot',team='Red',missile='m1',time=20.)]+[dict(kind='Hit',team='Red',missile='m1',time=30.+i) for i in range(3)]
        score=score_terminal(winner='Red',end_reason='ELIMINATION',spent_time=600.,hit_counts={'Red':3,'Blue':0},launched_missiles={'Red':1,'Blue':0},error=False)
        d=dict(schema='v1.1.0-hit-events-v1',distribution_version='1.1.0',score_basis='hit_events/all_fighters_remaining_missiles',spent_time=600.,time_bonus=score['time_bonus'],hit_counts={'Red':3,'Blue':0},launched_missiles={'Red':1,'Blue':0},hit_rates=score['hit_rates'],winner_hit_rate=3.)
        result=dict(status='success',own='Red',win=1,loss=0,draw=0,details={'0':dict(error=False,endReason='ELIMINATION',scores=score['scores'],diagnostics=d)})
        return physical,events,result

    def test_multihit_raw_score_and_full_stream_counts(self):
        physical,events,result=self.raw_boundary()
        self.assertGreater(verify_result(result)['scores']['Red'],1)
        self.assertLess(verify_result(result)['scores']['Blue'],0)
        self.assertEqual(verify_event_score(physical,events,result)['status'],'passed')
        for altered in (events[:-1],events+[events[0]]):
            with self.assertRaises(ValueError):verify_event_score(physical,altered,result)
        bad=copy.deepcopy(physical);bad[-1]['state']['fighters'].pop('Blue/0')
        with self.assertRaises(ValueError):verify_event_score(bad,events,result)

    def test_actual_zip_raw_boundary_and_cold_limit(self):
        from final_check_result import check_result as check_final
        _,_,result=self.raw_boundary();card=dict(color='Red',seed=123,opponent='H4')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'0').mkdir();save(p/'0/validation_results.json',result);(p/'match.log').write_text('synthetic only')
            m=dict(card=card,includes_first_model_load=True,model_warmup=False,torch_threads=1,python_version=[3,10,0],distribution_version='1.1.0',seed=123,cpu_affinity=[0,1,2,3],peak_rss_bytes=512*1024**2,team_action_seconds={'Red':[.1],'Blue':[.1]},first_factory_inclusive_seconds={'Red':[.2],'Blue':[.2]})
            save(p/'metrics.json',m);self.assertEqual(check_final(p,card)['status'],'passed')
            m['first_factory_inclusive_seconds']['Red']=[3.];save(p/'metrics.json',m)
            with self.assertRaises(ValueError):check_final(p,card)

if __name__=='__main__':unittest.main()
