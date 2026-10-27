import bz2
import copy
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'experiments/2026-10-27_o1-generator-rest'))
from audit import episode_pair


def fixture(root):
    spec=dict(binding=dict(opponent='B26'),weight_sha256='0'*64,
        opponent_binding=dict(packages=dict(B26=dict(members={'model.pth':'1'*64},certificate_sha256='2'*64))))
    blob=bz2.compress(b'stdlib dummy moment fixture, never native')
    block=dict(file='0000.bz2',bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest())
    adapter=dict(trainable_players=[0,1,2,3],frozen_players=[4,5,6,7],replay_player_ids=[0,1,2,3],
                 submitted_policy_calls=4,outer_model_inferences=0,outer_distribution_samples=0,shared_policy_instances=1)
    stats=dict(inference_calls=dict(Learner=4,FrozenL50=4),extra_forward_calls=0,extra_sample_calls=0,
               frozen_factories=1,frozen_resets=1,frozen_forward_calls=4)
    ep=dict(steps=1,outcome={},score={},reward_total={},policy_map=['Learner']*4+['FrozenL50']*4,
            adapter=adapter,blocks=[block],record_hidden_in=False,optimizer_updates=0,recorder=stats)
    trace=dict(frames=2,steps=1,trace_sha256='3'*64,initial_state_sha256='4'*64,config_sha256='5'*64)
    for mode in ('normal','measured'):
        p=root/mode;(p/'moments').mkdir(parents=True)
        (p/'moments/0000.bz2').write_bytes(blob)
        def save(name,x):(p/name).write_text(json.dumps(x))
        save('episode.json',ep);save('trace_manifest.json',trace)
        save('weight_load.json',dict(strict_equal=True,sha256='0'*64,finite_tensors=315,warmup_forwards=0))
        save('opponent_package.json',dict(members={'model.pth':'1'*64},certificate_sha256='2'*64))
        save('opponent_weight_load.json',dict(strict_equal=True,sha256='1'*64,finite_tensors=315,warmup_forwards=0))
        with gzip.open(p/'common.jsonl.gz','wt') as f:
            for label in ('Learner','FrozenL50'):
                for i in range(4):
                    f.write(json.dumps(dict(kind='policy',policy=label,cold_model=i==0,agent=f'Enemy{i}'))+'\n')
    return spec


class AuditTests(unittest.TestCase):
    def test_fixed_policy_evidence_accepts_complete_consistent_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);spec=fixture(root)
            result=episode_pair(root/'normal',root/'measured',spec)
            self.assertTrue(result['b26_single_policy_four_hidden_streams_verified'])

    def test_wrong_weight_or_warmup_is_rejected(self):
        for change in ({'sha256':'9'*64},{'warmup_forwards':1}):
            with self.subTest(change=change),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);spec=fixture(root);p=root/'normal/opponent_weight_load.json'
                x=json.loads(p.read_text());x.update(change);p.write_text(json.dumps(x))
                with self.assertRaises(AssertionError):episode_pair(root/'normal',root/'measured',spec)

    def test_multiple_factories_are_rejected_even_if_both_groups_agree(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);spec=fixture(root)
            for mode in ('normal','measured'):
                p=root/mode/'episode.json';x=json.loads(p.read_text());x['recorder']['frozen_factories']=4;p.write_text(json.dumps(x))
            with self.assertRaises(AssertionError):episode_pair(root/'normal',root/'measured',spec)

    def test_corrupted_raw_moment_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);spec=fixture(root);p=root/'normal/moments/0000.bz2'
            b=p.read_bytes();p.write_bytes(b[:-1]+bytes([b[-1]^1]))
            with self.assertRaises(AssertionError):episode_pair(root/'normal',root/'measured',spec)


if __name__=='__main__':unittest.main()
