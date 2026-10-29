"""新Sourceの実フック・境界教師・保存4セル・旧票拒否をstdlibで検査。"""
import ast,copy,hashlib,json,math,os,struct,sys,tempfile,types,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.terminal_teacher_raw import CONTRACT_ID
from kaggle_nb.o1_raw_boundary import CASES,teacher_probe
from kaggle_nb.o1_raw_native_gate import validate_report,validate_smoke_release,validate_responses,numeric_fault_reason,FLAGS,SCHEMA
from kaggle_nb.shared_source import verify_bundle
from test_o1_raw_contract import BASE,record,episode
HERE=ROOT/'experiments/2026-10-29_o1-raw-source-ready'
REF=json.loads((HERE/'source_reference.json').read_bytes())
def read_member(n):
    with zipfile.ZipFile(HERE/'bundles/o1_raw_learning_sources.zip') as z:return z.read(n).decode()

def native_fixture():
    proofs={}
    for mode in ('terminal','padding'):
        windows=[dict(players=[0],layout=dict(pad_before=16,pad_after=56)) for _ in range(4)]
        base=dict(mode=mode,real_trainer_batch_matches_replay=True,exact_other_batch_fields=True,exact_real_values_and_padding=True,terminal_windows=windows)
        proofs[mode]=base
        for case in CASES:
            p=copy.deepcopy(base)
            for w in p['terminal_windows']:_,w['synthetic_boundary']=teacher_probe(BASE,0,case)
            proofs[case+':'+mode]=p
    response={n:not n.startswith('loser_multihit:') for n in proofs}
    return dict(boundary_fault_reasons={'nan':'actor_advantage_guard','inf':'actor_advantage_guard','float32_loss_overflow':'fixed_result_numeric_guard'},teacher_batch_changed_by_case=response.copy(),critic_value_changed_by_case=response.copy(),terminal_value_target_changed=True,padding_value_target_changed=True,actor_value_changed_by_case={n:n.startswith('winner_multihit_positive:') for n in proofs},terminal_value_advantage_changed=False,padding_value_advantage_changed=False,boundary_faults_rejected={'nan':True,'inf':True,'float32_loss_overflow':True},schema=SCHEMA,teacher_contract=CONTRACT_ID,score_contract='official-raw-terminal-score-v1',status='passed',native=True,actor_return_weight=1,**{k:True for k in FLAGS},terminal_batch_provenance=proofs,gpu_uuid='synthetic_fixture_not_native',batch_sha256='a'*64,source_sha256=dict(original='b'*64,candidate='c'*64))

class Tests(unittest.TestCase):
    def test_full_archive_source_pins_and_frozen_train_replay_generator(self):
        verify_bundle(HERE/'bundles/o1_raw_learning_sources.zip',REF)
        old=json.loads((ROOT/'experiments/2026-10-29_o1-main/source_reference.json').read_bytes())
        for n in ['reference_train.py','repo/handyrl/train.py','repo/handyrl/ReplayBuffer.py','repo/handyrl/generation.py','helpers/training_adapter.py','repo/C0/model_config.json']:
            self.assertEqual(REF['files'][n],old['files'][n])
        self.assertIn('from src.terminal_teacher_raw import connect',read_member('project/kaggle_nb/terminal_teacher_hooks.py'))
        for n in REF['files']:
            if n.endswith('.py'):ast.parse(read_member(n),feature_version=(3,10))
    def test_unbound_seeds_shared_settings_and_no_launch(self):
        for mode in ('smoke','main'):
            a=json.loads(read_member(mode+'/Ctrain/config.json'));b=json.loads(read_member(mode+'/O1_raw/config.json'));a.pop('save_dir');b.pop('save_dir');self.assertEqual(a,b)
            self.assertEqual(a['pool']['seed'],'{'+mode.upper()+'_SEED}');self.assertEqual(a['train_args']['Learner']['actor_return_weight'],1)
        ns={};exec(read_member('raw_launch_policy.py'),ns)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'launch_policy.json').write_text(read_member('launch_policy.json'))
            with self.assertRaises(RuntimeError):ns['require_prepared_only'](p)
    def test_boundary_truth_is_separate_and_source_unchanged(self):
        for case in CASES:
            before=copy.deepcopy(BASE);values,proof=teacher_probe(BASE,0,case);self.assertEqual(BASE,before)
            self.assertTrue(proof['synthetic_teacher_only']);self.assertFalse(proof['actual_game_score']);self.assertEqual(proof['teacher_receipt']['schema'],CONTRACT_ID)
            if case.endswith('positive'):self.assertGreater(values[0],1)
            if case.endswith('negative'):self.assertLess(values[0],-1)
            if case=='timeup':self.assertEqual(set(values.values()),{0.})
    def test_float32_identity_boundary_accepts_no_change_and_rejects_false_response(self):
        values,_=teacher_probe(BASE,0,'loser_multihit')
        f32=lambda x:struct.unpack('f',struct.pack('f',x))[0]
        self.assertNotEqual(values[0],BASE['legacy_outcome']['0'])
        self.assertEqual(f32(values[0]),f32(BASE['legacy_outcome']['0']))
        r=native_fixture();validate_report(r)
        for changed in ('critic_value_changed_by_case','actor_value_changed_by_case'):
            b=copy.deepcopy(r);b[changed]['loser_multihit:terminal']=True
            with self.assertRaises(ValueError):validate_report(b)
        b=copy.deepcopy(r);b['critic_value_changed_by_case']['zero_shots:terminal']=False
        with self.assertRaises(ValueError):validate_report(b)
        for schema in ('o1-raw-fixed-batch-v2','o1-raw-fixed-batch-v3'):
            b=copy.deepcopy(r);b['schema']=schema
            with self.assertRaises(ValueError):validate_report(b)
    def test_actual_actor_numeric_guard_is_recognized_but_unrelated_errors_are_not(self):
        # Sourceの既存関数を変更せず実行。Tensor/MLはスタブし、拒否経路を検証。
        source=read_member('reward_factor.py');tree=ast.parse(source)
        nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('coefficient','actor_advantage')]
        ns={'math':math};exec(compile(ast.Module(body=nodes,type_ignores=[]),'reward_factor.py','exec'),ns)
        imitation=types.SimpleNamespace(sum=lambda:types.SimpleNamespace(item=lambda:0))
        diag=types.ModuleType('numeric_diagnostics');diag.current=lambda:None;diag.inspect_tensors=lambda v:any(not math.isfinite(x) for x in v.values())
        with patch.dict(sys.modules,{'numeric_diagnostics':diag}):
            for fault,value in [('nan',float('nan')),('inf',float('inf'))]:
                with self.assertRaises(ValueError) as caught:ns['actor_advantage']({'value':value,'return':.5},{'actor_return_weight':1},{'imitation':imitation})
                self.assertEqual(numeric_fault_reason(caught.exception,fault),'actor_advantage_guard')
        self.assertEqual(numeric_fault_reason(ValueError('nonfinite fixed-batch diagnostic'),'float32_loss_overflow'),'fixed_result_numeric_guard')
        for error in (ValueError('missing tensor'),ValueError('nonfinite advantage extra'),RuntimeError('nonfinite advantage')):
            with self.assertRaises(ValueError):numeric_fault_reason(error,'nan')
        with self.assertRaises(ValueError):numeric_fault_reason(ValueError('nonfinite advantage'),'float32_loss_overflow')
        r=native_fixture();r['boundary_fault_reasons']['nan']='unrelated_failure'
        with self.assertRaises(ValueError):validate_report(r)
    def test_native_gate_rejects_missing_cases_flags_old_and_tampered_teacher(self):
        r=native_fixture();self.assertIs(validate_report(r),r)
        bads=[]
        for flag in FLAGS:b=copy.deepcopy(r);b[flag]=False;bads.append(b)
        b=copy.deepcopy(r);b['boundary_faults_rejected']['float32_loss_overflow']=False;bads.append(b)
        b=copy.deepcopy(r);b['actor_value_changed_by_case']['winner_multihit_positive:terminal']=False;bads.append(b)
        b=copy.deepcopy(r);b['schema']='o1-fixed-batch-v2';bads.append(b)
        b=copy.deepcopy(r);b['native']=False;bads.append(b)
        b=copy.deepcopy(r);b['terminal_batch_provenance'].pop('timeup:padding');bads.append(b)
        b=copy.deepcopy(r);b['terminal_batch_provenance']['winner_multihit_positive:terminal']['terminal_windows'][0]['synthetic_boundary']['teacher_receipt']['teacher_outcome']['0']=0;bads.append(b)
        for b in bads:
            with self.assertRaises((ValueError,KeyError)):validate_report(b)
    def test_release_requires_new_contract_same_source_and_both_real_training_arms(self):
        r=native_fixture();g=dict(status='all_o1_raw_smoke_api_outputs_verified',teacher_contract=CONTRACT_ID,source_archive_sha256='a'*64,api_inventory_sha256='b'*64,native_verification_sha256='c'*64,fixed_batch_reports={'Ctrain':r,'O1_raw':r},training={a:dict(completed_matches=4,optimizer_updates=32,normal_shutdown=True) for a in ('Ctrain','O1_raw')})
        self.assertIs(validate_smoke_release(g,'a'*64),g)
        for field,value in [('status','all_smoke_api_outputs_verified'),('source_archive_sha256','f'*64),('api_inventory_sha256','')]:
            b=copy.deepcopy(g);b[field]=value
            with self.assertRaises(ValueError):validate_smoke_release(b,'a'*64)
        b=copy.deepcopy(g);b['training']['O1_raw']['completed_matches']=3
        with self.assertRaises(ValueError):validate_smoke_release(b,'a'*64)

    def test_actual_hook_single_generator_receipt_and_replay_contract(self):
        ns={};exec(read_member('project/kaggle_nb/terminal_teacher_hooks.py'),ns)
        r=record();ep=episode(r);calls=[]
        class G:
            def __init__(self):self.env=types.SimpleNamespace(terminal_score_record=lambda:copy.deepcopy(r),_terminal_score_probe=types.SimpleNamespace(saved=False))
            def execute(self,models,args):calls.append('execute');return ep
        generation=types.ModuleType('handyrl.generation');generation.Generator=G
        handy=types.ModuleType('handyrl');handy.__path__=[]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);saved=[];io=types.ModuleType('io_utils');io.arm_dir=lambda:p
            def save(path,v):path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(v))
            io.save=save;io.read=lambda path:json.loads(Path(path).read_bytes());io.append=lambda path,v:saved.append(v)
            with patch.dict(sys.modules,{'handyrl':handy,'handyrl.generation':generation,'io_utils':io}),patch.dict(os.environ,{'POOL_TEACHER_ARM':'O1_raw'}):
                ns['install']();ns['install']();out=G().execute({},dict(match_info=dict(pool=dict(index=0))))
                self.assertEqual(calls,['execute']);self.assertTrue(any(abs(v)>1 for v in out['outcome'].values()));self.assertEqual(ep['outcome'],r['legacy_outcome'])
                receipt=io.read(p/'episodes/0000/terminal_teacher.json');self.assertEqual(receipt['schema'],CONTRACT_ID)
                out['args']=dict(match_info=dict(pool=dict(index=0)));out['policy_map']=['Learner']+['']*7
                replay=types.SimpleNamespace(pool_records=0)
                def original(replay,episode):replay.pool_records+=1
                ns['replay_note'](replay,out,original);self.assertEqual(replay.pool_records,1);self.assertEqual(saved[0]['teacher_contract'],CONTRACT_ID)
                receipt['schema']='terminal-teacher-v1';save(p/'episodes/0000/terminal_teacher.json',receipt)
                with self.assertRaises(ValueError):ns['replay_note'](replay,out,original)
                self.assertEqual(replay.pool_records,1)
                G._terminal_teacher_contract='terminal-teacher-v1'
                with self.assertRaises(ValueError):ns['install']()
    def test_actual_padding_validator_keeps_raw_terminal_values_and_real_moments(self):
        ns={};exec(read_member('terminal_batch.py'),ns)
        layout=ns['window_layout'](100,16,64,'padding');self.assertEqual((layout['pad_before'],layout['pad_after']),(16,56))
        controls=[];candidates=[];masks=[];old=[];new=[]
        for target in (2.2,-2.2,.4,0.):
            old.append([[1.]]);new.append([[target]])
            controls.append([[[0.]]]*16+[[[.1]]]*8+[[[1.]]]*56)
            candidates.append([[[0.]]]*16+[[[.1]]]*8+[[[target]]]*56)
            masks.append([[[0]]]*16+[[[1]]]*8+[[[0]]]*56)
        ns['validate_window_values'](controls,candidates,masks,old,new,[layout]*4)
        broken=copy.deepcopy(candidates);broken[0][-1]=[[1.]]
        with self.assertRaises(ValueError):ns['validate_window_values'](controls,broken,masks,old,new,[layout]*4)
        broken=copy.deepcopy(candidates);broken[0][16]=[[.2]]
        with self.assertRaises(ValueError):ns['validate_window_values'](controls,broken,masks,old,new,[layout]*4)

    def test_preview_has_four_cells_and_rejects_before_runtime(self):
        nb=json.loads((HERE/'smoke_preview.ipynb').read_bytes());self.assertEqual(len(nb['cells']),4)
        first=nb['cells'][0]['source'];tree=ast.parse(first);prefix=[]
        for n in tree.body:
            prefix.append(n)
            if isinstance(n,ast.If):break
        with self.assertRaises(RuntimeError):exec(compile(ast.Module(body=prefix,type_ignores=[]),'preview','exec'),{})
        self.assertIn('load_state_dict',read_member('gpu_verify.py'));self.assertIn('synthetic_boundary',read_member('terminal_batch.py'))
        self.assertFalse(any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))

if __name__=='__main__':unittest.main()
