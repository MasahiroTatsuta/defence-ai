"""O1固定batch検査の純粋境界・回収ゲート。NN/Ray/NumPyはimportしない。"""
import ast
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'experiments/2026-10-28_o1-through-zip'
spec = importlib.util.spec_from_file_location('o1_terminal_batch', SOURCE / 'terminal_batch.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def values(mode='padding', total=200):
    layout = m.window_layout(total, 16, 64, mode)
    before, after = layout['pad_before'], layout['pad_after']
    real = total - layout['start']
    a = [[[0.0]]] * before + [[[0.125]]] * real + [[[-1.0]]] * after
    b = [[[0.0]]] * before + [[[0.125]]] * real + [[[-0.375]]] * after
    mask = [[[0]]] * before + [[[1]]] * real + [[[0]]] * after
    return copy.deepcopy(([a]*4, [b]*4, [mask]*4, [[[-1.0]]]*4,
                          [[[-0.375]]]*4, [layout]*4))


def receipt():
    flags = ('exact_original_control_losses_gradients_adam_update',
        'exact_sampled_batch_reference_control', 'exact_padding_reference_control',
        'exact_predictions_and_rng', 'exact_dense_return_targets_losses_gradients',
        'terminal_value_advantage_changed', 'padding_dense_return_unchanged',
        'exact_real_values_and_padding', 'padding_value_advantage_changed')
    r = dict(schema='o1-fixed-batch-v2', status='passed', native=True, actor_return_weight=1,
             **dict.fromkeys(flags, True))
    r['terminal_batch_provenance'] = {mode:dict(mode=mode, real_trainer_batch_matches_replay=True,
        exact_other_batch_fields=True, exact_real_values_and_padding=True,
        terminal_windows=[dict(layout=m.window_layout(200,16,64,mode)) for _ in range(4)])
        for mode in ('terminal', 'padding')}
    return r


class WindowTests(unittest.TestCase):
    def test_full_terminal(self):
        self.assertEqual(m.window_layout(200,16,64,'terminal'), dict(start=120,end=200,
                         train_start=136,pad_before=0,pad_after=0))
        m.validate_window_values(*values('terminal'))

    def test_short_terminal_has_front_and_back_padding(self):
        self.assertEqual(m.window_layout(200,16,64,'padding'), dict(start=192,end=200,
                         train_start=192,pad_before=16,pad_after=56))
        m.validate_window_values(*values())

    def test_short_episode_front_padding(self):
        self.assertEqual(m.window_layout(64,16,64,'terminal')['pad_before'],16)
        m.validate_window_values(*values('terminal',64))

    def test_invalid_windows(self):
        for params in ((63,16,64,'terminal'), (200,16,64,'other'),(200,0,64,'padding'),
                       (200,16,8,'padding'),(200,-1,64,'terminal')):
            with self.subTest(params=params), self.assertRaises(ValueError):
                m.window_layout(*params)

    def test_real_value_mutation_rejected(self):
        v=values(); v[1][0][16]=[[0.3]]
        with self.assertRaisesRegex(ValueError,'real moment'): m.validate_window_values(*v)

    def test_front_padding_mutation_rejected(self):
        v=values(); v[0][0][0]=[[-1.0]]
        with self.assertRaisesRegex(ValueError,'front padding'): m.validate_window_values(*v)

    def test_back_padding_mutation_rejected(self):
        v=values(); v[1][0][-1]=[[0.0]]
        with self.assertRaisesRegex(ValueError,'terminal padding'): m.validate_window_values(*v)

    def test_mask_mutation_rejected(self):
        v=values(); v[2][0][-1]=[[1]]
        with self.assertRaisesRegex(ValueError,'episode mask'): m.validate_window_values(*v)

    def test_missing_window_or_row_rejected(self):
        for field in (0,1,2,3,4,5):
            v=values();v[field].pop()
            with self.subTest(field=field),self.assertRaises(ValueError):m.validate_window_values(*v)
        v=values();v[0][0].pop()
        with self.assertRaisesRegex(ValueError,'shape'): m.validate_window_values(*v)


class GateTests(unittest.TestCase):
    def test_new_complete_report_accepted(self):
        r=receipt();self.assertIs(m.validate_fixed_batch_report(r),r)

    def test_every_missing_or_false_flag_rejected(self):
        good=receipt()
        for key in good.keys()-{'terminal_batch_provenance'}:
            for value in (None,False):
                r=copy.deepcopy(good);r[key]=value
                with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                    m.validate_fixed_batch_report(r)

    def test_old_pass_report_rejected(self):
        r=receipt();r.pop('schema')
        with self.assertRaises(ValueError):m.validate_fixed_batch_report(r)

    def test_no_padding_or_missing_provenance_rejected(self):
        for field in ('pad_before','pad_after'):
            r=receipt();r['terminal_batch_provenance']['padding']['terminal_windows'][0]['layout'][field]=0
            with self.subTest(field=field),self.assertRaises(ValueError):m.validate_fixed_batch_report(r)
        r=receipt();r['terminal_batch_provenance'].pop('terminal')
        with self.assertRaises(ValueError):m.validate_fixed_batch_report(r)

    def test_sampled_batch_never_replaced_and_compared_before_windows(self):
        tree=ast.parse((SOURCE/'gpu_verify.py').read_text())
        verify=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='verify')
        stores=[n for n in ast.walk(verify) if isinstance(n,ast.Subscript) and isinstance(n.ctx,ast.Store)
                and isinstance(n.value,ast.Name) and n.value.id=='bundle']
        self.assertEqual(stores,[])
        calls=[n for n in ast.walk(verify) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)]
        sample_compare=next(n for n in calls if n.func.id=='equal' and any(isinstance(a,ast.Constant)
                            and a.value=='sampled original vs Ctrain alpha1' for a in n.args))
        builder=next(n for n in calls if n.func.id=='build_terminal_batch')
        self.assertLess(sample_compare.lineno,builder.lineno)
        runs=[n for n in calls if n.func.id=='run' and len(n.args)==2]
        self.assertEqual(len(runs),2)
        modes=next(n for n in ast.walk(verify) if isinstance(n,ast.For)
                   and isinstance(n.target,ast.Name) and n.target.id=='mode')
        self.assertEqual(ast.literal_eval(modes.iter),('terminal','padding'))

    def test_both_native_and_host_recovery_enforce_gate(self):
        for name in ('run_native.py','launch.py'):
            tree=ast.parse((SOURCE/name).read_text())
            self.assertTrue(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
                and n.func.id=='validate_fixed_batch_report' for n in ast.walk(tree)),name)

    def test_numpy_conversion_retained_for_both_batches(self):
        tree=ast.parse((SOURCE/'terminal_batch.py').read_text())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
            and n.func.id=='map_r' and n.args and isinstance(n.args[0],ast.Call)
            and isinstance(n.args[0].func,ast.Name) and n.args[0].func.id=='make_batch']
        expected=ast.parse('lambda v: to_torch(v) if isinstance(v, np.ndarray) else v',mode='eval').body
        self.assertEqual(len(calls),2)
        self.assertTrue(all(ast.dump(n.args[1])==ast.dump(expected) for n in calls))


if __name__=='__main__': unittest.main()
