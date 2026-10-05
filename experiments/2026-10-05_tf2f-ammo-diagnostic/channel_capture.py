"""Original capture unchanged; additionally export post-hidden fingerprint."""
from capture_runtime import Capture as OriginalCapture
from snapshot_core import fingerprint
from trace_io import save
from logits_check import layout, inspect, encode_array, hidden_tree, check_hidden_tree


class Capture(OriginalCapture):
    def __init__(self,*args):
        super().__init__(*args)
        self.nn_checks = 0

    def install(self):
        super().install()
        import importlib
        import torch
        from pathlib import Path
        save(self.dest/'cpu_model_environment.json',dict(cpu_capability=torch.backends.cpu.get_cpu_capability(),
            torch_threads=torch.get_num_threads(),interop_threads=torch.get_num_interop_threads(),
            deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
            cpuinfo=Path('/proc/cpuinfo').read_text(),torch_config=torch.__config__.show()))
        from ASRCAISim1.plugins.HandyRLUtility.util import map_r
        cls = importlib.import_module('SubmissionAgent.R8ContestTorchNNSampleForHandyRL').R8ContestTorchNNSampleForHandyRL
        forward, capture = cls.forward, self
        def checked(model,obs,state,seq_len=None,mask=None):
            answer = forward(model,obs,state,seq_len,mask)
            native_obs = map_r(obs,lambda v:v.detach().numpy().squeeze(0))
            mapping = layout(native_obs,model.action_space,model.model_config,model.entity_embeds)
            logits = answer['policy'].detach().numpy().squeeze(0)
            hidden = map_r(answer['hidden'],lambda v:v.detach().numpy().squeeze(0))
            values,_ = check_hidden_tree(hidden_tree(hidden))
            assert logits.shape == (37,) and len(values) == 512, 'fixed policy/hidden shape mismatch'
            diagnostics = inspect(logits.tolist(),mapping,values)
            if not diagnostics['valid']:
                save(capture.dest/'nn_validation_failure.json',dict(logits=encode_array(logits),hidden=hidden_tree(hidden),diagnostics=diagnostics))
                raise AssertionError('NN logits/hidden failed mask-aware checks; see saved raw diagnostics')
            capture.nn_checks += 1
            return answer
        cls.forward = checked

    def flush(self,action_time):
        saved = list(self.pending)
        super().flush(action_time)
        if saved:
            for entry,value in zip(self.entries[-len(saved):],saved):
                entry['hidden_after_sha256'] = fingerprint(value['hidden_after'])

    def close(self,completed):
        super().close(completed)
        save(self.dest/'nn_validation_manifest.json',dict(completed=completed,checked_forward_calls=self.nn_checks,
            invalid_calls=0,legal_logits_finite=True,hidden_finite=True,only_frozen_mask_negative_inf_allowed=True))
