"""Read-only capture of actual NN arguments/output at the frozen ammo frame."""
import copy
import importlib
from channel_capture import Capture as ChannelCapture
from ammo_core import tree, tree_hash, verify_tree
from snapshot_core import fingerprint
from trace_io import save
from logits_check import encode_array, hidden_tree


class Capture(ChannelCapture):
    def install(self):
        super().install()
        from ASRCAISim1.plugins.HandyRLUtility.util import map_r
        cls = importlib.import_module('SubmissionAgent.R8ContestTorchNNSampleForHandyRL').R8ContestTorchNNSampleForHandyRL
        original, capture = cls.forward, self
        self.selected = False
        def forward(model, obs, state, seq_len=None, mask=None):
            if capture.selected:
                assert capture.forward_count == 0
                capture.forward_count += 1
                converted = lambda x: x.detach().numpy().copy() if x is not None else None
                capture.nn_before = dict(observation=map_r(obs,converted),hidden=map_r(state,converted),
                    seq_len=copy.deepcopy(seq_len),mask=map_r(mask,converted) if mask is not None else None)
            answer = original(model,obs,state,seq_len,mask)
            if capture.selected:
                capture.nn_logits = answer['policy'].detach().numpy().squeeze(0).copy()
            return answer
        cls.forward = forward

    def before_infer(self):
        assert not self.selected
        self.selected, self.forward_count = True, 0

    def after_infer(self, snapshot):
        assert self.selected and self.forward_count == 1
        snapshot.update(actual_model_arguments=copy.deepcopy(self.nn_before),
            policy_logits=self.nn_logits.copy(),hidden_after_sha256=fingerprint(snapshot['hidden_after']))
        self.selected = False

    def flush(self, action_time):
        values = list(self.pending)
        super().flush(action_time)
        for entry,value in zip(self.entries[-len(values):] if values else [],values):
            index = self.entries.index(entry)
            encoded = dict(observation=tree(value['observation']),hidden_before=tree(value['hidden']),
                rng_before=tree(value['rng_before']),rng_after=tree(value['rng_after']),
                actual_model_arguments=tree(value['actual_model_arguments']),
                hidden_after=hidden_tree(value['hidden_after']),policy_logits=encode_array(value['policy_logits']))
            for name in ('observation','hidden_before','rng_before','rng_after','actual_model_arguments'):
                verify_tree(encoded[name])
            assert tree_hash(encoded['observation']) == value['observation_sha256']
            assert tree_hash(encoded['hidden_before']) == value['hidden_sha256']
            assert tree_hash(encoded['rng_before']) == value['rng_before_sha256']
            assert tree_hash(encoded['rng_after']) == value['rng_after_sha256']
            filename = f'ammo_snapshot_{index:02d}.json'
            save(self.dest/filename,encoded)
            from hashlib import sha256
            entry.update(full_input_file=filename,full_input_sha256=sha256((self.dest/filename).read_bytes()).hexdigest(),
                policy_logits_sha256=fingerprint(value['policy_logits']),
                model_arguments_sha256=fingerprint(value['actual_model_arguments']))
