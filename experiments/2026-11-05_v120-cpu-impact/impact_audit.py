"""native原票の数値を独立再集計。物理効果とNN感度を採否・性能標本へ変換しない。"""
import math
from common import read

def verify_impact(root,job,spec):
 versions={}
 for version,manifest in [('1.1.0',spec['old_distribution']),('1.2.0',spec['distribution'])]:
  environment=read(root/('environment_'+version+'.json'));assert environment['distribution_version']==version
  assert {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==manifest['wheels']
  p=read(root/('impact_'+version+'.json'));assert p['status']=='native_impact_probe_complete' and p['distribution_version']==version and p['seed']==job['seed'] and len(p['repeats'])==3
  assert len(p['cpu_affinity'])<=4 and p['official_matches']==0 and p['isolated_diagnostics_only'] is True
  repetitions=[]
  for rep in p['repeats']:
   assert len(rep['turns'])==8 and len({(x['yaw_deg'],x['down_deg']) for x in rep['turns']})==8
   pairs=[]
   for down in [0,20]:
    for yaw in [30,90]:
     left=next(x for x in rep['turns'] if x['yaw_deg']==-yaw and x['down_deg']==down);right=next(x for x in rep['turns'] if x['yaw_deg']==yaw and x['down_deg']==down)
     omega_l,omega_r=left['first_control']['omegaB'],right['first_control']['omegaB'];assert all(math.isfinite(v) for v in omega_l+omega_r+[left['altitude_drop'],right['altitude_drop']])
     pitch_gap=abs(omega_l[1]-omega_r[1]);drop_gap=abs(left['altitude_drop']-right['altitude_drop'])
     pairs.append(dict(yaw_abs_deg=yaw,down_deg=down,left_pitch_rate=omega_l[1],right_pitch_rate=omega_r[1],pitch_rate_gap=pitch_gap,pitch_symmetric_at_1e8=pitch_gap<=1e-8,left_altitude_drop=left['altitude_drop'],right_altitude_drop=right['altitude_drop'],drop_gap=drop_gap,isolated_drop_symmetric_at_1mm=drop_gap<=.001))
   track=rep['IRST'];assert track['track_count']==len(track['raw_UUIDs'])==len(track['raw_direction_vectors']) and track['track_count']>=2
   assert track['UUID_sorted']==(track['raw_UUIDs']==sorted(track['raw_UUIDs']))
   if version=='1.2.0':assert track['UUID_sorted'] and all(v=='blocked_for_agent' for v in rep['coordinate_permissions'].values())
   assert rep['R0_permutation']['rows']>=2 and len(rep['R0_permutation']['checks'])==2
   assert all(math.isfinite(c['max_finite_logit_delta']) for c in rep['R0_permutation']['checks'])
   repetitions.append(dict(turn_symmetry=pairs,raw_IRST_direction_order_sha256=track['raw_direction_order_sha256'],canonical_IRST_direction_sha256=track['canonical_direction_sha256'],coordinate_permissions=rep['coordinate_permissions'],NN_permutation_checks=rep['R0_permutation']['checks']))
  versions[version]=dict(repetitions=repetitions,initial_physics_sha256=[r['initial_physics_sha256'] for r in p['repeats']],cpu_affinity=p['cpu_affinity'],cpu_models=p['cpu_models'],raw_IRST_order_unique=len({r['IRST']['raw_direction_order_sha256'] for r in p['repeats']}),canonical_IRST_unique=len({r['IRST']['canonical_direction_sha256'] for r in p['repeats']}))
 assert versions['1.1.0']['cpu_affinity']==versions['1.2.0']['cpu_affinity'] and versions['1.1.0']['cpu_models']==versions['1.2.0']['cpu_models']
 assert versions['1.1.0']['initial_physics_sha256']==versions['1.2.0']['initial_physics_sha256']
 return dict(status='all_raw_independently_verified',job='impact',verified_matches=0,versions=versions,same_CPU_old_and_new=True,same_initial_physics=True,official_matches=0,performance_samples_added=0,observation_and_control_diagnostics_only=True,long_horizon_hidden_sensitivity_measured=False)
