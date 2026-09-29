"""SHA照合済み一時コピーだけに、数値監査と例外伝播を追加。"""
import ast
import hashlib
import json
from pathlib import Path
import sys

def one(source,old,new):
    assert source.count(old)==1,old[:100]
    return source.replace(old,new)

def patch(source):
    source=one(source,'# training\n','# training\nfrom numeric_diagnostics import DiagnosticMonitor, run_guarded, checked_update, raise_if_failed, check_outputs\n')
    source=one(source,'        self.args = args\n        if torch.cuda.is_available():','        self.args = args\n        self.diagnostic = DiagnosticMonitor(self)\n        if torch.cuda.is_available():')
    source=one(source,'        self.update_flag = True\n        model_state_dict, steps = self.update_queue.get()\n        self.update_count += 1\n        return model_state_dict, steps','        return checked_update(self)')
    source=one(source,'            batch = self.batcher.batch()', "            self.diagnostic.stage = 'batch_wait'\n            self.diagnostic.snapshot = {}\n            batch = self.batcher.batch()")
    source=one(source,'            losses, dcnt, = compute_loss(batch, self.trained_model, hidden, self.args, self.replay_buffer)',
                     '            self.diagnostic.begin(batch, hidden)\n            losses, dcnt, = compute_loss(batch, self.trained_model, hidden, self.args, self.replay_buffer)\n            self.diagnostic.snapshot["losses"] = losses\n            self.diagnostic.check("loss", losses)')
    source=one(source,"            losses['total'].backward()\n            nn.utils.clip_grad_norm_(self.params, 4.0)\n            self.optimizer.step()",
                     "            self.diagnostic.stage = 'backward'\n            losses['total'].backward()\n            self.diagnostic.gradients('gradients_before_clip')\n            norm = nn.utils.clip_grad_norm_(self.params, 4.0)\n            self.diagnostic.check('gradient_norm', norm)\n            self.diagnostic.gradients('gradients_after_clip')\n            self.diagnostic.stage = 'optimizer_step'\n            self.optimizer.step()\n            self.diagnostic.after_step()")
    source=one(source,"    outputs = forward_prediction(model, hidden, batch, args)\n","    outputs = forward_prediction(model, hidden, batch, args)\n    check_outputs('prediction', outputs)\n")
    source=one(source,"    def run(self):\n        print(self.args['learner_name'],'waiting training')",
                     "    def run(self):\n        return run_guarded(self, self._run_unchecked)\n\n    def _run_unchecked(self):\n        print(self.args['learner_name'],'waiting training')")
    source=one(source,'    def isRunning(self):\n        return self.count_active_worker()',
                     '    def isRunning(self):\n        raise_if_failed(self.trainer)\n        return self.count_active_worker()')
    source=one(source,"        # 経過時間による終了判定\n", "        if steps >= self.args.get('diagnostic_max_updates', float('inf')):\n            self.shutdown_flag = True\n            print('Diagnostic update target reached.')\n\n        # 経過時間による終了判定\n")
    ast.parse(source);return source

def main(payload):
    p=payload/'sample/handyrl/train.py';source=p.read_text();result=patch(source)
    p.write_text(result)
    record=dict(file=str(p.relative_to(payload)),before_sha256=hashlib.sha256(source.encode()).hexdigest(),after_sha256=hashlib.sha256(result.encode()).hexdigest())
    (payload.parent/'training_patch.json').write_text(json.dumps(record,indent=2))

if __name__=='__main__':main(Path(sys.argv[1]))
