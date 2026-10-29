"""O1_rawの教師→CPU原票→固定N統計の境界検査。stdlibのみ、native/MLなし。"""
import copy,hashlib,json,math,random,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.terminal_teacher import connect as old_connect
from src.terminal_teacher_raw import connect, CONTRACT_ID, SCORE_CONTRACT_ID, float32_witness
from src.official_terminal_score import score_terminal
from src.official_raw_result import verify_result
from kaggle_nb.o1_raw_cpu_check import check_result,score_row
from kaggle_nb.o1_raw_evaluate import evaluate,final_decision

SOURCE=ROOT/'experiments/2026-10-27_o1-generator-native/runs/002_pair/job01/recovered/files'
BASE=json.loads(next(SOURCE.rglob('terminal_score_probe.json')).read_bytes())

def record(hits=3,shots=1,reason='ELIMINATION',winner='Red'):
    r=copy.deepcopy(BASE)
    for f in r['final_fighters'].values():f['remaining_missiles']=f['initial_missiles']
    for t in ('Red','Blue'):
        left=shots if t=='Red' else 1
        for f in r['final_fighters'].values():
            if f['team']!=t:continue
            n=min(left,f['initial_missiles']);f['remaining_missiles']-=n;left-=n
        assert not left
    r['initial_missiles']={t:sum(f['initial_missiles'] for f in r['initial_fighters'].values() if f['team']==t) for t in ('Red','Blue')}
    r['remaining_missiles']={t:sum(f['remaining_missiles'] for f in r['final_fighters'].values() if f['team']==t) for t in ('Red','Blue')}
    r['launched_missiles']={t:r['initial_missiles'][t]-r['remaining_missiles'][t] for t in ('Red','Blue')};r['hit_counts']=dict(Red=hits,Blue=0)
    r['raw_winner']=winner;r['legacy_outcome']={p:0 if not winner else 1 if t==winner else -1 for p,t in r['player_teams'].items()}
    r['official']=score_terminal(winner=winner or 'Draw',end_reason=reason,spent_time=600.,hit_counts=r['hit_counts'],launched_missiles=r['launched_missiles'],error=False)
    r['candidate_utility_by_player']={p:r['official']['utilities'][t] for p,t in r['player_teams'].items()}
    return r

def episode(r):return dict(outcome=copy.deepcopy(r['legacy_outcome']),score=copy.deepcopy(r['legacy_manager_score']),moment=[object()],reward_total={'x':1},match_maker_result={'winner':'Blue'})
def result(r,own='Red'):
    official=r['official'];winner=r['raw_winner'];draw=not official['decisive']
    return dict(status='success',own=own,win=int(not draw and own==winner),loss=int(not draw and own!=winner),draw=int(draw),details={'0':dict(error=False,red_error_message='',blue_error_message='',endReason=official['end_reason'],scores=official['scores'],diagnostics=dict(schema='v1.1.0-hit-events-v1',distribution_version='1.1.0',score_basis='hit_events/all_fighters_remaining_missiles',spent_time=600.,hit_counts=r['hit_counts'],launched_missiles=r['launched_missiles'],hit_rates=official['hit_rates'],time_bonus=official['time_bonus'],winner_hit_rate=official['hit_rates'].get(winner,0.)))})
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,allow_nan=False)+'\n')

def case(path,r,own='Red'):
    card=dict(color=own,seed=123,opponent='H4',variant='O1_raw',card_id='synthetic')
    save(path/'0/validation_results.json',result(r,own))
    save(path/'metrics.json',dict(card=card,team_action_seconds={'Red':[.1],'Blue':[.1]},distribution_version='1.1.0',seed=123,python_version=[3,10,0],python_executable='/fixture/python',includes_first_model_load=True,model_warmup=False,peak_rss_bytes=512*1024**2,cpu_affinity=[0,1,2,3],torch_threads=1,factory_seconds_by_package={'PoolFocal':[.01],'H4':[.01]}))
    (path/'match.log').write_text('synthetic evidence, not native\n');return card

class RawTests(unittest.TestCase):
    def test_unclipped_target_and_old_contract_preserved(self):
        r=record();ep=episode(r);before=copy.deepcopy(r);rng=random.getstate();control,c=connect(ep,r,'Ctrain');out,proof=connect(ep,r,'O1_raw')
        self.assertIs(control,ep);self.assertEqual(proof['schema'],CONTRACT_ID);self.assertFalse(proof['clipping']);self.assertFalse(proof['native_numeric_update_verified'])
        self.assertTrue(any(v>1 for v in out['outcome'].values()));self.assertTrue(any(v< -1 for v in out['outcome'].values()))
        self.assertEqual(out['outcome'],r['candidate_utility_by_player']);self.assertEqual(proof['changed_fields'],['outcome'])
        for k in ep.keys()-{'outcome'}:self.assertIs(out[k],ep[k])
        self.assertEqual(r,before);self.assertEqual(random.getstate(),rng)
        with self.assertRaises(ValueError):old_connect(ep,r,'O1')
        with self.assertRaises(ValueError):connect(ep,r,'O1')
    def test_terminal_and_range_boundaries(self):
        for hits,shots,reason,winner in [(0,0,'ELIMINATION','Red'),(1,1,'ELIMINATION','Red'),(3,1,'PENALTY','Red'),(3,1,'TIMEUP',''),(3,1,'ELIMINATION','Blue')]:
            with self.subTest(hits=hits,reason=reason,winner=winner):
                r=record(hits,shots,reason,winner);out,_=connect(episode(r),r,'O1_raw');self.assertEqual(out['outcome'],r['candidate_utility_by_player']);verify_result(result(r))
    def test_tamper_counts_scores_player_assignment_and_nonfinite(self):
        for field in ('counts','fighter_bool','utility','official_bool','score','nan','inf','missing','error'):
            r=record()
            if field=='counts':r['hit_counts']['Red']=True
            elif field=='fighter_bool':next(iter(r['final_fighters'].values()))['remaining_missiles']=False
            elif field=='utility':r['candidate_utility_by_player'][next(iter(r['player_teams']))]=0.
            elif field=='official_bool':r['official']['hit_rates']['Blue']=False
            elif field=='score':r['official']['scores']['Red']+=.01
            elif field in ('nan','inf'):r['legacy_manager_score'][next(iter(r['player_teams']))]=float(field)
            elif field=='missing':del r['final_fighters'][next(iter(r['final_fighters']))]
            else:r['status']='failed'
            with self.subTest(field=field),self.assertRaises((ValueError,KeyError)):connect(episode(r),r,'O1_raw')
    def test_float32_safety_is_not_a_native_optimizer_claim(self):
        for x in (True,'1',float('nan'),float('inf'),10**50):
            with self.assertRaises(ValueError):float32_witness(x)
        r=record(hits=10**40)
        with self.assertRaises(ValueError):connect(episode(r),r,'O1_raw')
        ep=episode(r);self.assertIs(connect(ep,r,'Ctrain')[0],ep)
        # target castがfiniteでも二乗誤差はoverflowし得る。GPU損失/grad検査は別gate。
        self.assertTrue(math.isfinite(float32_witness(1e20)))
        with self.assertRaises(ValueError):float32_witness((1e20)**2/2)
    def test_cpu_negative_and_greater_than_one_scores_are_not_clipped(self):
        for own in ('Red','Blue'):
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp);r=record();card=case(p,r,own);report=check_result(p,card);row=score_row(p,card);self.assertIs(row['verified'],False)
                self.assertEqual(report['scores'],r['official']['scores']);self.assertEqual(row['score'],r['official']['scores'][own]);self.assertEqual(row['score_contract'],SCORE_CONTRACT_ID)
                self.assertEqual(row['raw_result_sha256'],hashlib.sha256((p/'0/validation_results.json').read_bytes()).hexdigest());self.assertEqual(report['cold']['status'],'passed')
    def test_cpu_rejects_false_success_nan_forgery_and_timeout(self):
        for field in ('score','counts','winner_rate','draw','error','boolflag','missingteam','timeout','cold','rss','affinity','traceback'):
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp);r=record();card=case(p,r);data=json.loads((p/'0/validation_results.json').read_bytes());detail=data['details']['0'];m=json.loads((p/'metrics.json').read_bytes())
                if field=='score':detail['scores']['Red']+=.01
                elif field=='counts':detail['diagnostics']['hit_counts']['Red']=-1
                elif field=='winner_rate':detail['diagnostics']['winner_hit_rate']=0.
                elif field=='draw':data.update(win=0,draw=1)
                elif field=='error':detail['error']=None
                elif field=='boolflag':data['win']=True
                elif field=='missingteam':del detail['scores']['Blue']
                elif field=='timeout':m['team_action_seconds']['Red']=[3.]
                elif field=='cold':m['team_action_seconds']['Red']=[2.99];m['factory_seconds_by_package']['PoolFocal']=[.02]
                elif field=='rss':m['peak_rss_bytes']=int(7.5*1024**3)
                elif field=='affinity':m['cpu_affinity']=[0,0,1,2]
                else:(p/'match.log').write_text('Traceback (most recent call last)')
                save(p/'0/validation_results.json',data);save(p/'metrics.json',m)
                with self.subTest(field=field),self.assertRaises((ValueError,AssertionError,KeyError)):check_result(p,card)

class StatisticsTests(unittest.TestCase):
    def setUp(self):
        old=json.loads((ROOT/'experiments/2026-10-29_o1-cpu-plan/cards.json').read_bytes());self.cards=[]
        for c in old:
            c=dict(c,route='O1_raw',variant='O1_raw' if c['variant']=='O1' else c['variant']);self.cards.append(c)
    def rows(self,phase,stage):
        return [dict(c,score=(1.2+.001*(c['seed']%3)) if c['variant']=='O1_raw' else -.2,score_contract=SCORE_CONTRACT_ID,raw_result_sha256='a'*64,verified=True,error=None) for c in self.cards if c['phase']==phase and c['stage']==stage]
    def test_unbounded_scores_full_four_gates(self):
        reports=[]
        for phase in ('exploration','confirmation'):
            for stage in ('main','guard'):
                r=evaluate(self.rows(phase,stage),self.cards,'O1_raw',phase,stage);self.assertEqual(r['status'],'passed');reports.append(r)
        self.assertTrue(final_decision(reports,'O1_raw').startswith('statistical_candidate'))
        with self.assertRaises(ValueError):final_decision(reports[:3],'O1_raw')
    def test_missing_duplicate_bad_contract_false_verified_and_nan(self):
        rows=self.rows('exploration','main')
        bads=[rows[:-1],rows+[rows[0]],[dict(r,score_contract='old') for r in rows],[dict(r,raw_result_sha256='') for r in rows],[dict(r,verified=False) for r in rows],[dict(r,error='timeout') for r in rows],[dict(r,score=float('nan')) for r in rows],[dict(r,score=True) for r in rows]]
        for bad in bads:
            with self.assertRaises(ValueError):evaluate(bad,self.cards,'O1_raw','exploration','main')
        with self.assertRaises(ValueError):evaluate(rows,self.cards+[self.cards[30]],'O1_raw','exploration','main')
    def test_both_contrasts_and_zero_se_guard_remain(self):
        rows=self.rows('exploration','main');rows=[dict(r,score=2.) if r['variant']=='Ctrain' else r for r in rows]
        self.assertEqual(evaluate(rows,self.cards,'O1_raw','exploration','main')['status'],'not_passed')
        equal=[dict(r,score=.5) for r in rows];self.assertEqual(evaluate(equal,self.cards,'O1_raw','exploration','main')['status'],'not_passed')
        rows=self.rows('exploration','guard');rows=[dict(r,score=-.8) if r['variant']=='O1_raw' and r['opponent']=='H4' else r for r in rows]
        self.assertEqual(evaluate(rows,self.cards,'O1_raw','exploration','guard')['status'],'not_passed')
    def test_existing_native_probes_and_cpu_resources_replay(self):
        probes=ROOT/'experiments/2026-10-29_o1-main/runs/001_main/job01/recovered/files/o1_main_20261028T151132Z/main/Ctrain/episodes'
        files=sorted(probes.glob('*/terminal_score_probe.json'));self.assertEqual(len(files),115)
        for f in files:
            r=json.loads(f.read_bytes());ep=episode(r)
            self.assertIs(connect(ep,r,'Ctrain')[0],ep)
            self.assertEqual(connect(ep,r,'O1_raw')[0]['outcome'],old_connect(ep,r,'O1')[0]['outcome'])
        old=ROOT/'experiments/2026-10-24_rcap-performance-exploration';conditions={}
        for f in sorted(old.glob('runs/*/job01/recovered/files/*/run/*/metrics.json')):
            m=json.loads(f.read_bytes());c=m['card'];conditions.setdefault((c['opponent'],c['color']),f)
        self.assertEqual(len(conditions),10)
        for f in conditions.values():
            m=json.loads(f.read_bytes());self.assertEqual(check_result(f.parent,m['card'])['status'],'passed')

    def test_no_local_native_or_ml(self):
        self.assertFalse(any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))

if __name__=='__main__':unittest.main()
