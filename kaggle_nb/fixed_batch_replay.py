"""固定batchも凍結ReplayBufferと同じplayer/turnフィルタで再構成する。"""

def player_replay_moments(moments_all, player, args):
    cfg=args['replay_buffer_config']
    if not all(cfg.get(k) is True for k in ('independent_replay_for_each_player','discard_untrainable_players','ignore_noaction_timesteps')):
        raise ValueError('frozen independent player replay contract required')
    # ReplayBuffer.add_episodesのignore_noaction分岐と同じ式。観測値やoutcomeは変更しない。
    moments = [{k: v for (k, v) in m.items()} for m in moments_all if player in m['turn']]
    indices=[i for i,m in enumerate(moments_all) if player in m['turn']]
    if not moments or any(m['observation'][player] is None for m in moments):
        raise ValueError('selected real replay moments lack observations')
    return moments,indices
