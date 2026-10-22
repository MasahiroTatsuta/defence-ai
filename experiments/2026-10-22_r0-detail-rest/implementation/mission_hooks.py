"""既存の実計算だけを記録する。代替標的照会・行動介入・真値参照なし。"""
import importlib
from evidence import native, rng, typed
from native_hooks import NativeHooks, GATES
from nn_tree import encode


class MissionHooks(NativeHooks):
    def __init__(self, recorded, common_stream, decisions_stream, live=False):
        if live:
            raise ValueError('diagnostics cannot change behavior')
        super().__init__(recorded, common_stream, decisions_stream, live=False)

    def observe(self, agent, observation, kind):
        name = agent.getFullName()
        when = float(agent.manager.getElapsedTime())
        self.observed_times[name] = when
        self.common.write(dict(kind='observation', time=when, agent=name, observation_sha256=typed(observation)))
        if not self.recorded:
            return
        if kind != 'L50':
            raise ValueError('only focal R0 can have detailed hooks')
        if not next(iter(agent.parents.values())).isAlive():
            self.views.pop(name, None)
            return
        view = self.l50_view(agent)
        # Track2Dは実際に収集済みのセンサー航跡。敵ミサイルの真の距離を求めない。
        view['shared_mws'] = [[native(t.to_json()) for t in tracks] for tracks in agent.mws]
        view['max_enemy'] = agent.maxEnemyNum
        self.views[name] = dict(view=view, observation_sha256=typed(observation))
        self.decisions.write(dict(kind='observation_detail', time=when, agent=name, view=view,
                                  observation=encode(observation), observation_sha256=typed(observation)))

    def before_deploy(self, agent, action, kind):
        if not self.recorded or not next(iter(agent.parents.values())).isAlive():
            return None
        name = agent.getFullName()
        if kind != 'L50' or name not in self.views or name in self.pending:
            raise ValueError('missing observation or unresolved deploy')
        parent, = agent.parents.values()
        record = self.views[name]
        row = dict(kind='mission_decision', agent=name, time=record['view']['time'],
                   team=parent.getTeam(), asset=parent.getFullName(),
                   view=record['view'], observation_sha256=record['observation_sha256'],
                   original_action=native(action), original_action_sha256=typed(action),
                   action_mask=native(agent.action_mask), gates={},
                   epoch_elapsed=float(agent.manager.getTime() - agent.manager.getEpoch()),
                   last_shot_elapsed_before=self.shot_ages(agent, dict(agent.actionInfos[parent.getFullName()].lastShotTimes)),
                   gate_config=dict(max_enemy=agent.maxEnemyNum, max_simultaneous=agent.maxSimulShot,
                       interval=float(agent.shotIntervalTable[action[0].get('shotInterval', 0)]),
                       threshold=float(agent.shotThresholdTable[action[0].get('shotThreshold', 0)])))
        if not agent.use_Rmax_fire:
            raise ValueError('fixed R0 Rmax fire contract changed')
        self.pending[name] = row
        return None

    def after_deploy(self, agent, action, kind, prior):
        if not self.recorded:
            return
        name = agent.getFullName()
        if name not in self.pending:
            return
        row = self.pending[name]
        parent, = agent.parents.values()
        info = agent.actionInfos[parent.getFullName()]
        if row['original_action'] != native(action) or row['original_action_sha256'] != typed(action):
            raise ValueError('diagnostic changed original action')
        row.update(not_evaluated=[k for k in GATES if k not in row['gates']], live=False,
                   effective_target=int(action[0]['target']) if row['gates']['fire_accepted'] else 0,
                   native_fire_flag=bool(info.launchFlag), native_target_id=str(info.target.truth),
                   native_last_action=native(agent.last_action_obs),
                   native_decision=native(agent.observables[parent.getFullName()]['decision']),
                   last_shot_elapsed_after=self.shot_ages(agent, dict(info.lastShotTimes)))
        self.decisions.write(row)
        del self.pending[name]

    def install_policy(self, module, kind):
        super().install_policy(module, kind)
        cls = module.CpuPolicy if kind == 'L50' else module.H4Policy
        original = cls.step

        def step(policy, observation, reward, done, info, name, observation_space, action_space):
            self.common.write(dict(kind='policy_reward', agent=name, time=self.observed_times[name],
                                   reward_sha256=typed(reward), done=bool(done)))
            return original(policy, observation, reward, done, info, name, observation_space, action_space)
        cls.step = step

    def install_forward(self, module):
        super().install_forward(module)
        if not self.recorded:
            return
        cls = importlib.import_module(module.__name__ + '.R8ContestTorchNNSampleForHandyRL').R8ContestTorchNNSampleForHandyRL
        checked = cls.forward

        def forward(model, obs, state, seq_len=None, mask=None):
            inputs, before = encode([obs, state, seq_len, mask]), rng()
            answer = checked(model, obs, state, seq_len, mask)
            after = rng()
            context = self.policy_context
            self.decisions.write(dict(kind='nn_detail', time=context['time'], agent=context['agent'],
                inputs=inputs, output=encode(answer), rng_before=before, rng_after=after))
            if rng() != after:
                raise ValueError('detailed NN observer consumed RNG')
            return answer
        cls.forward = forward
