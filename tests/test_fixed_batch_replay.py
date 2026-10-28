import ast,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.fixed_batch_replay import player_replay_moments
ARGS=dict(replay_buffer_config=dict(independent_replay_for_each_player=True,discard_untrainable_players=True,ignore_noaction_timesteps=True))
FROZEN=ROOT/'experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/reward_r1_main_retry2_20261020T035154Z/repo/handyrl/ReplayBuffer.py'
class Replay(unittest.TestCase):
 def test_matches_real_frozen_expression(self):
  tree=ast.parse(FROZEN.read_text());candidates=[n for n in ast.walk(tree) if isinstance(n,ast.ListComp) and "if player in m['turn']" in ast.unparse(n)]
  self.assertEqual(len(candidates),1)
  ms=[dict(turn=[0],observation={0:{'enemy_2d':[1]}}),dict(turn=[],observation={0:None})]
  expected=eval(compile(ast.Expression(candidates[0]),'real_replay_filter','eval'),dict(moments_all=ms,player=0))
  got,indices=player_replay_moments(ms,0,ARGS);self.assertEqual(got,expected);self.assertEqual(indices,[0])
  self.assertIs(got[0]['observation'],ms[0]['observation'])
 def test_flags_not_relaxed(self):
  for k in ARGS['replay_buffer_config']:
   a=dict(replay_buffer_config=dict(ARGS['replay_buffer_config']));a['replay_buffer_config'][k]=False
   with self.assertRaises(ValueError):player_replay_moments([],0,a)
 def test_invalid_trainable_observation_rejected(self):
  with self.assertRaises(ValueError):player_replay_moments([dict(turn=[0],observation={0:None})],0,ARGS)
if __name__=='__main__':unittest.main()
