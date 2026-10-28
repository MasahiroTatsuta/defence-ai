"""実Learnerの重み再読込ASTでC0上書きを再現し、R0参照の修正を検査。"""
import ast,copy,importlib.util,json,sys,unittest,zipfile
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.o1_initial_binding import bind_initial_weight,validate_initial_binding
BASE=ROOT/'experiments/2026-10-28_o1-gpu-first'
FIX=ROOT/'experiments/2026-10-28_o1-initial-weight-repair'
FROZEN=ROOT/'experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/reward_r1_main_retry2_20261020T035154Z'

def config(mode='smoke',arm='Ctrain',fixed=False):
    with zipfile.ZipFile((FIX if fixed else BASE)/'bundles/o1_learning_sources.zip') as z:
        return json.loads(z.read(f'{mode}/{arm}/config.json'))


def actual_initial_reload(cfg):
    tree=ast.parse((FROZEN/'repo/handyrl/train.py').read_text())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Learner')
    init=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
    loop=next(n for n in init.body if isinstance(n,ast.For) and 'policyConfig' in ast.dump(n.target))
    branch=loop.body[0];assert isinstance(branch,ast.If)
    nodes=branch.body[1:3]
    assert isinstance(nodes[0],ast.Assign) and nodes[0].targets[0].id=='initial_weight_ref'
    assert isinstance(nodes[1],ast.If)
    old={'dummy_entity':'C0','other':'old'};r0={'dummy_entity':'R0','other':'e30'}
    class Model:
        def __init__(self):self.state=copy.deepcopy(r0)
        def load_state_dict(self,state,strict=False):self.state=copy.deepcopy(state)
    m=Model();initial=cfg['policy_config']['Learner']['initial_weight']
    state=r0 if initial=='{RUNTIME}/initial/model.pth' else old
    mm=SimpleNamespace(getInitialWeight=SimpleNamespace(remote=lambda name:[state]))
    ns=dict(self=SimpleNamespace(match_maker=mm,models={'Learner':m}),policyName='Learner',
            ray=SimpleNamespace(get=lambda x:x),to_torch=lambda x:x)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'actual_frozen_learner_reload','exec'),ns)
    return m.state,r0


class BindingTests(unittest.TestCase):
    def test_actual_reload_reproduces_old_failure(self):
        actual,expected=actual_initial_reload(config());self.assertNotEqual(actual,expected)
        self.assertNotEqual(actual['dummy_entity'],expected['dummy_entity'])

    def test_actual_reload_fixed_r0(self):
        actual,expected=actual_initial_reload(config(fixed=True));self.assertEqual(actual,expected)

    def test_all_old_settings_rejected(self):
        for mode in ('smoke','main'):
            for arm in ('Ctrain','O1'):
                with self.subTest(mode=mode,arm=arm),self.assertRaises(ValueError):
                    validate_initial_binding(config(mode,arm),'{RUNTIME}/initial/model.pth')

    def test_all_four_fixed_settings_and_only_intended_change(self):
        for mode in ('smoke','main'):
            for arm in ('Ctrain','O1'):
                before=config(mode,arm);after=config(mode,arm,True)
                self.assertTrue(validate_initial_binding(after,'{RUNTIME}/initial/model.pth'))
                self.assertEqual(bind_initial_weight(before),after)
                after['policy_config']['Learner']['initial_weight']=before['policy_config']['Learner']['initial_weight']
                self.assertEqual(before,after)

    def test_original_config_not_mutated(self):
        before=config();saved=copy.deepcopy(before);bind_initial_weight(before);self.assertEqual(before,saved)

    def test_runtime_path(self):
        cfg=bind_initial_weight(config(),'/tmp/real/initial/model.pth')
        self.assertTrue(validate_initial_binding(cfg,'/tmp/real/initial/model.pth'))

    def test_wrong_initial_or_class_or_opponent_rejected(self):
        cfg=config(fixed=True)
        for section,key,value in (('Learner','initial_weight',None),('Learner','model_class','Other'),('FrozenL50','initial_weight','R0')):
            bad=copy.deepcopy(cfg);bad['policy_config'][section][key]=value
            with self.subTest(section=section,key=key),self.assertRaises(ValueError):
                validate_initial_binding(bad,'{RUNTIME}/initial/model.pth')

    def test_other_source_members_unchanged(self):
        with zipfile.ZipFile(BASE/'bundles/o1_learning_sources.zip') as a,zipfile.ZipFile(FIX/'bundles/o1_learning_sources.zip') as b:
            changed={n for n in a.namelist() if n!='source_manifest.json' and a.read(n)!=b.read(n)}
            self.assertEqual(changed,{'run_native.py'}|{f'{mode}/{arm}/config.json' for mode in ('smoke','main') for arm in ('Ctrain','O1')})
            self.assertEqual(set(b.namelist())-set(a.namelist()),{'helpers/o1_initial_binding.py'})

    def test_runtime_validation_precedes_arm_launch(self):
        with zipfile.ZipFile(FIX/'bundles/o1_learning_sources.zip') as z:tree=ast.parse(z.read('run_native.py'))
        calls={n.func.id:n.lineno for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
        self.assertLess(calls['validate_initial_binding'],calls['run_arm'])

if __name__=='__main__':unittest.main()
