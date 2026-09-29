"""既存構成を壊さず、疎通だけの設定を生成する。"""
import copy

def make_config(base, save_dir):
    config = copy.deepcopy(base)
    config['save_dir'] = str(save_dir)
    args = config['train_args']['Learner']
    args.update(num_gpus=1, epochs=2, time_limit=1800,
                minimum_episodes=4, update_episodes=4, batch_size=4,
                checkpoint_interval=1, num_batchers=1,
                policy_to_imitate=[], eval_rate=0.0,
                worker={'num_parallel': 2}, worker_options={'num_cpus': 0.5})
    args['replay_buffer_config'].update(maximum_episodes=64, capacity=20000)
    config['policy_config']['Learner']['initial_weight'] = None
    config['match_maker_args']['match_config'].pop('expert_ratio', None)
    return config
