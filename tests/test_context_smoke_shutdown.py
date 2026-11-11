"""Exercise the actual extracted feed method with a fake base; no Ray/torch imports."""
import ast,threading,time,types,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FILE=ROOT/'experiments/2026-11-11_context-residual/training_overlay_v5/helpers/pool_hooks.py'

class ShutdownTests(unittest.TestCase):
    def run_case(self,super_publishes):
        class Base:
            def feed_episodes(self,episodes):
                self.num_returned_episodes+=1
                if super_publishes:self.update_model(None,32)
        tree=ast.parse(FILE.read_text());factory=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='runtime_classes')
        cls=next(n for n in factory.body if isinstance(n,ast.ClassDef) and n.name=='PoolLearner')
        def checkpoint(learner,state,steps):learner.checkpoints+=1
        ns=dict(Learner=Base,atomic_checkpoint=checkpoint,time=time,raise_if_failed=lambda t:None)
        exec(compile(ast.Module(body=[cls],type_ignores=[]),str(FILE),'exec'),ns)
        obj=ns['PoolLearner'].__new__(ns['PoolLearner']);obj.pool_mutex=threading.RLock()
        obj.pool=dict(mode='smoke');obj.num_returned_episodes=7;obj.pool_published_steps=31;obj.checkpoints=0;obj.updates=0
        obj.trainer=types.SimpleNamespace(steps=32,pool_clock={'deadline':time.monotonic()+10},pool_stop=threading.Event(),pool_consumed=threading.Event())
        def update():obj.updates+=1;obj.update_model(None,32)
        obj.update=update;obj.feed_episodes([object()])
        self.assertEqual(obj.checkpoints,1);self.assertEqual(obj.updates,0 if super_publishes else 1)
        self.assertEqual(obj.pool_published_steps,32);self.assertTrue(obj.shutdown_flag)
        self.assertTrue(obj.trainer.pool_stop.is_set());self.assertTrue(obj.trainer.pool_consumed.is_set())
    def test_super_already_published_32_no_second_queue_wait(self):self.run_case(True)
    def test_unpublished_final_steps_published_once(self):self.run_case(False)

if __name__=='__main__':unittest.main()
