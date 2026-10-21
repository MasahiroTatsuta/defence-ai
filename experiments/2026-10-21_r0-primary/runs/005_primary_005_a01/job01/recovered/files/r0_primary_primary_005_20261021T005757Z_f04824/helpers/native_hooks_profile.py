"""ZIP内ソースをハッシュ照合した後にだけ設置する実験用フック。"""
import ast
import copy
import importlib
from pathlib import Path
import time

from evidence import native, typed, rng
from shadow import Assignment, nr1

GATES = ('target_requested', 'track_available', 'launchable', 'simultaneous_ok',
         'r_norm', 'range_ok', 'elapsed_since_shot', 'interval_ok', 'fire_accepted')


def deploy_tree(source, live=False):
    tree = ast.parse(source)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'R8ContestPyAgentSample01')
    fn = copy.deepcopy(next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'deploy'))
    expressions = {
        'shotTarget >= 0': 'target_requested',
        'shotTarget < len(self.lastTrackInfo)': 'track_available',
        'parent.isLaunchableAt(self.lastTrackInfo[shotTarget])': 'launchable',
        'flyingMsls < self.maxSimulShot': 'simultaneous_ok',
        'calcRNorm(parent, myMotion, t, False)': 'r_norm',
        'r <= shotThreshold': 'range_ok',
        'self.manager.getTime() - actionInfo.lastShotTimes[t.truth]': 'elapsed_since_shot',
        'self.manager.getTime() - actionInfo.lastShotTimes[t.truth] >= shotInterval': 'interval_ok',
    }
    counts = dict.fromkeys(expressions, 0)

    class Wrap(ast.NodeTransformer):
        def visit(self, node):
            if isinstance(node, ast.expr) and ast.unparse(node) in expressions:
                code = ast.unparse(node); counts[code] += 1
                label = 'fire_accepted' if code == 'shotTarget >= 0' and counts[code] == 2 else expressions[code]
                return ast.copy_location(ast.Call(ast.Attribute(ast.Name('_diag', ast.Load()), 'tap', ast.Load()),
                    [ast.Name('self', ast.Load()), ast.Constant(label), self.generic_visit(node)], []), node)
            return super().visit(node)
    fn = Wrap().visit(fn)
    assert counts == {k: 2 if k == 'shotTarget >= 0' else 1 for k in expressions}, counts
    if live:
        # 元のinterval成立ブロックで、発射時刻を書き込む直前にだけ選ぶ。
        # 元tはゲート評価に使った航跡のまま。書込み先は実際の標的にする。
        updates = [n for n in ast.walk(fn) if isinstance(n, ast.Assign) and
                   ast.unparse(n) == 'actionInfo.lastShotTimes[t.truth] = self.manager.getTime()']
        assert len(updates) == 1, 'original accepted-shot timestamp changed'
        update = updates[0]
        class Bind(ast.NodeTransformer):
            def visit_Assign(self, node):
                if node is not update: return self.generic_visit(node)
                return ast.parse('''shotTarget = _diag.select_target(self, action, pIdx, shotTarget)
actionInfo.lastShotTimes[self.lastTrackInfo[shotTarget].truth] = self.manager.getTime()''').body
        fn = Bind().visit(fn)
    loop = next(n for n in fn.body if isinstance(n, ast.For) and ast.unparse(n.target) == '(pIdx, parent)')
    index = next(i for i, n in enumerate(loop.body) if isinstance(n, ast.If) and
                 isinstance(n.test, ast.BoolOp) and '_diag.tap' in ast.unparse(n.test))
    loop.body.insert(index, ast.parse('_diag.tap(self, "flying_missiles", flyingMsls)').body[0])
    return ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])), counts


def track_record(track, index):
    serialized = native(track.to_json())
    return dict(index=index, id=str(track.truth), pos=native(track.pos()), vel=native(track.vel()),
                crs=serialized['crs'])


class NativeHooks:
    """truth recorderへの参照を持たない。追加観測をNNへ返さない。"""
    def __init__(self, recorded, common_stream, decisions_stream, live=False):
        self.recorded, self.common, self.decisions = recorded, common_stream, decisions_stream
        assert not live or recorded
        self.live = live
        self.reset()

    def reset(self):
        self.assignment = Assignment(); self.views = {}; self.pending = {}; self.raw = {}
        self.observed_times = {}
        self.friend_initial = {}
        self.native_seconds = dict(Red=0., Blue=0.); self.extra_seconds = 0.
        self.policy_context = None; self.range_context = None
        self.profile_phase="idle";self.profile_callback_intervals=[];self.profile_original_intervals=[]

    def profile_original(self, label, agent, original, *args):
        started=time.perf_counter()
        try:return original(agent,*args)
        finally:self.profile_original_intervals.append(dict(kind=label,phase=self.profile_phase,
            team=next(iter(agent.parents.values())).getTeam(),start=started,end=time.perf_counter()))

    def tap(self, agent, key, value):
        gates = self.pending[agent.getFullName()]['gates']
        assert key not in gates, 'duplicate gate evaluation '+key
        gates[key] = native(value)
        return value

    def l50_view(self, agent):
        parent, = agent.parents.values()
        own = parent.getFullName()
        names = [own]+[name for name, _ in parent.observables.at_p('/shared/fighter').items() if name != own]
        assert len(names) == len(agent.ourMotion) == len(agent.ourObservables) == 5
        friends = {}
        for name, obs, motion in zip(names, agent.ourObservables, agent.ourMotion):
            alive = bool(native(obs.at('isAlive')))
            key=(parent.getTeam(),name)
            if obs.contains_p('/spec/weapon/numMsls'):
                initial=int(native(obs.at_p('/spec/weapon/numMsls')))
                assert key not in self.friend_initial or self.friend_initial[key]==initial
                self.friend_initial[key]=initial
            else:
                assert not alive and key in self.friend_initial, 'missing live/initial friendly spec'
                initial=self.friend_initial[key]
            remaining=(int(native(obs.at_p('/weapon/remMsls'))) if obs.contains_p('/weapon/remMsls') else None)
            friends[name] = dict(alive=alive, initial_missiles=initial,
                remaining_missiles=remaining,
                pos=native(motion.pos()) if alive else None, vel=native(motion.vel()) if alive else None)
        return dict(time=float(agent.manager.getElapsedTime()), epoch=float(agent.manager.getEpoch().origin.value),
            team=parent.getTeam(), asset=own, friends=friends,
            tracks=[track_record(t, i) for i, t in enumerate(agent.lastTrackInfo)],
            crs=native(agent.ourMotion[0].to_json())['crs'], minimum_v=float(agent.minimumV),
            mws_count=len(agent.mws[0]), turn_table=native(agent.turnTable))

    def observe(self, agent, observation, kind):
        name = agent.getFullName()
        self.observed_times[name] = float(agent.manager.getElapsedTime())
        self.common.write(dict(kind='observation', time=float(agent.manager.getElapsedTime()), agent=name,
                               observation_sha256=typed(observation)))
        if not self.recorded: return
        parent, = agent.parents.values()
        if not parent.isAlive():
            self.views.pop(name, None)
            return
        if kind == 'L50':
            view = self.l50_view(agent)
            self.assignment.observe(view)
            self.views[name] = dict(kind=kind, view=view, agent=agent, observation=observation)
        else:
            self.views[name] = dict(kind=kind, agent=agent, view=dict(time=float(agent.manager.getElapsedTime()),
                team=parent.getTeam(), asset=parent.getFullName(),
                tracks=[track_record(t, i) for i, t in enumerate(agent.lastTrackInfo)]), observation=observation)

    def before_deploy(self, agent, action, kind):
        if not self.recorded: return None
        name = agent.getFullName()
        if not next(iter(agent.parents.values())).isAlive(): return None
        if name not in self.views: return None
        record = self.views[name]
        row = dict(kind=kind, agent=name, time=record['view']['time'], team=record['view']['team'],
                   asset=record['view']['asset'], view=record['view'], original_action=native(action),
                   applied_action=native(action), gates={})
        row['original_action_sha256'] = typed(action)
        self.pending[name] = row
        if kind == 'L50':
            row['LI1'] = self.assignment.propose(record['view'], action,
                lambda delta: agent.ourMotion[0].dirPtoH(delta, [0., 0., 0.], 'FSD', False))
            row['raw_rnorm'] = dict(self.raw.get(name, {}))
            row['action_mask'] = native(agent.action_mask)
            parent, = agent.parents.values()
            prior = dict(agent.actionInfos[parent.getFullName()].lastShotTimes)
            row['last_shot_elapsed_before'] = self.shot_ages(agent, prior)
            row['epoch_elapsed'] = float(agent.manager.getTime()-agent.manager.getEpoch())
            row['gate_config'] = dict(max_enemy=agent.maxEnemyNum, max_simultaneous=agent.maxSimulShot,
                interval=float(agent.shotIntervalTable[action[0].get('shotInterval', 0)]),
                threshold=float(agent.shotThresholdTable[action[0].get('shotThreshold', 0)]))
            return prior
        obs = native(record['observation']); own, escorted = obs['own'], obs['escorted']
        row['observation'] = obs
        row['estimated_escort_id'] = (str(agent.lastTrackInfo[int(escorted[4])-1].truth)
                                     if escorted[0] > .5 else None)
        row['raw_rnorm'] = dict(self.raw.get(name, {}))
        context = self.policy_context_h4.get(name, {})
        row['H4_waypoint_shadow'] = dict(eligible=(int(own[8]) in (1,4) and obs['threat'][0] <= .5
            and min(own[5:8]) >= context['margin_km'] and not context['flanked_after'] and
            own[9] > 0 and escorted[0] > .5 and escorted[5] <= 1), **context)
        return None

    @staticmethod
    def shot_ages(agent, history):
        return {str(key): float(agent.manager.getTime()-stamp) for key, stamp in history.items()}

    def select_target(self, agent, action, parent_index, original_index):
        assert self.live and parent_index == 0 and len(agent.parents) == 1
        row = self.pending[agent.getFullName()]
        assert original_index+1 == int(action[0]['target']) > 0
        assert 'NR1' not in row and 'fire_accepted' not in row['gates']
        for key in ('target_requested','track_available','launchable','simultaneous_ok','range_ok','interval_ok'):
            assert row['gates'][key] is True, key
        parent, = agent.parents.values()
        # 元ゲートがepochを挿入済みの場合もあるが、この場では履歴を書き換えない。
        prior = dict(agent.actionInfos[parent.getFullName()].lastShotTimes)
        gate_view = dict(row, gates=dict(row['gates'], fire_accepted=True))
        row['NR1_candidates'] = self.nr_candidates(agent, action, prior, gate_view)
        row['NR1'] = nr1(int(action[0]['target']), row['NR1_candidates'])
        selected = row['NR1']['proposed_target']
        assert 1 <= selected <= len(agent.lastTrackInfo)
        row['applied_action'][0]['target'] = selected
        return selected-1

    def after_deploy(self, agent, action, kind, prior):
        if not self.recorded or agent.getFullName() not in self.pending: return
        row = self.pending[agent.getFullName()]
        if kind == 'L50':
            row['not_evaluated'] = [k for k in GATES if k not in row['gates']]
            assert 'fire_accepted' in row['gates']
            if 'NR1' not in row:
                assert not self.live or not row['gates']['fire_accepted'], 'accepted shot missed live binding'
                row['NR1_candidates'] = self.nr_candidates(agent, action, prior, row)
                row['NR1'] = nr1(int(action[0]['target']), row['NR1_candidates'])
            row['native_last_action_sha256'] = typed(agent.last_action_obs)
            parent, = agent.parents.values()
            info = agent.actionInfos[parent.getFullName()]
            row.update(live=self.live, effective_target=(row['applied_action'][0]['target']
                       if row['gates']['fire_accepted'] else 0),
                native_last_action=native(agent.last_action_obs), native_fire_flag=bool(info.launchFlag),
                native_target_id=str(info.target.truth), native_decision=native(agent.observables[parent.getFullName()]['decision']),
                last_shot_elapsed_after=self.shot_ages(agent, info.lastShotTimes))
        else:
            row['fire_accepted'] = bool(agent.launchFlag)
        assert row['original_action'] == native(action), 'NN action mutated'
        assert row['original_action_sha256'] == typed(action), 'NN action type/bytes mutated'
        if not self.live or kind != 'L50':
            assert row['original_action'] == row['applied_action'], 'shadow changed action'
        self.decisions.write(row)
        del self.pending[agent.getFullName()]

    def nr_candidates(self, agent, action, prior, row):
        act = action[0]; original = int(act['target'])
        if not row['gates']['fire_accepted']: return []
        assert agent.use_Rmax_fire
        parent, = agent.parents.values()
        threshold = float(agent.shotThresholdTable[act.get('shotThreshold', 0)])
        interval = float(agent.shotIntervalTable[act.get('shotInterval', 0)])
        assert float(row['raw_rnorm'][str(original-1)]) == row['gates']['r_norm'], 'stale raw RNorm cache'
        candidates = []
        for i, track in enumerate(agent.lastTrackInfo[:agent.maxEnemyNum]):
            raw = row['raw_rnorm'][str(i)]
            if i+1 == original:
                gates = {k: row['gates'][k] for k in GATES if k in row['gates']}
                passed = True
            else:
                gates = dict(mask_ok=bool(agent.action_mask[0]['target'][i+1] == 1))
                passed = gates['mask_ok']
                if passed:
                    # 読取り照会は代替標的だけに一度。元標的のAPI/履歴更新を再実行しない。
                    gates['launchable'] = bool(parent.isLaunchableAt(track)); passed = gates['launchable']
                if passed:
                    gates['simultaneous_ok'] = row['gates']['flying_missiles'] < agent.maxSimulShot
                    passed = gates['simultaneous_ok']
                if passed:
                    gates['range_ok'] = raw <= threshold; passed = gates['range_ok']
                if passed:
                    gates['elapsed_since_shot'] = float(agent.manager.getTime()-prior.get(track.truth, agent.manager.getEpoch()))
                    gates['interval_ok'] = bool(gates['elapsed_since_shot'] >= interval)
                    passed = gates['interval_ok']
            candidates.append(dict(target=i+1, raw_rnorm=raw, all_pass=bool(passed), gates=gates))
        return candidates

    def install(self, packages):
        installed = []
        self.policy_context_h4 = {}
        for kind, package in packages.items():
            module = importlib.import_module(package)
            cls = module.getUserAgentClass({})
            agent_module = importlib.import_module(cls.__module__)
            if self.recorded and kind == 'L50':
                tree, counts = deploy_tree(Path(agent_module.__file__).read_text(), self.live)
                namespace = dict(agent_module.__dict__, _diag=self)
                exec(compile(tree, agent_module.__file__+'#readonly-gates', 'exec'), namespace)
                cls.deploy = namespace['deploy']
                installed.append(dict(package=package, gates=counts))
                self.install_raw_cache(cls, agent_module)
            elif self.recorded:
                original_range = cls._rNorm
                def capture_range(a, motion, track, original=original_range):
                    answer = original(a, motion, track)
                    index = next(i for i, t in enumerate(a.lastTrackInfo) if t is track)
                    self.raw.setdefault(a.getFullName(), {})[str(index)] = float(answer)
                    return answer
                cls._rNorm = capture_range
            observe, deploy, control = cls.makeObs, cls.deploy, cls.control
            def observed(a, original=observe, kind=kind):
                started = time.perf_counter()
                self.raw[a.getFullName()] = {}
                try:
                    result = self.profile_original('makeObs',a,original); self.observe(a, result, kind); return result
                finally:
                    ended=time.perf_counter();team=next(iter(a.parents.values())).getTeam()
                    self.native_seconds[team] += ended-started
                    self.profile_callback_intervals.append(dict(phase=self.profile_phase,team=team,kind='makeObs',start=started,end=ended))
            def deployed(a, action, original=deploy, kind=kind):
                started = time.perf_counter()
                try:
                    prior = self.before_deploy(a, action, kind)
                    result = self.profile_original('deploy',a,original,action)
                    self.after_deploy(a, action, kind, prior)
                    return result
                finally:
                    ended=time.perf_counter();team=next(iter(a.parents.values())).getTeam()
                    self.native_seconds[team] += ended-started
                    self.profile_callback_intervals.append(dict(phase=self.profile_phase,team=team,kind='deploy',start=started,end=ended))
            def controlled(a, original=control):
                started = time.perf_counter()
                try:
                    result = self.profile_original('control',a,original)
                    self.common.write(dict(kind='control', time=float(a.manager.getElapsedTime()), agent=a.getFullName(),
                        commands=native(a.commands)))
                    return result
                finally:
                    ended=time.perf_counter();team=next(iter(a.parents.values())).getTeam()
                    self.native_seconds[team] += ended-started
                    self.profile_callback_intervals.append(dict(phase=self.profile_phase,team=team,kind='control',start=started,end=ended))
            cls.makeObs, cls.deploy, cls.control = observed, deployed, controlled
            self.install_policy(module, kind)
        return installed

    def install_raw_cache(self, cls, module):
        original_relative, original_rnorm = cls.makeFriendEnemyRelativeStateObservation, module.calcRNorm
        def relative(a, parent, obs, motion, track):
            assert self.range_context is None
            self.range_context = (a, track, motion is a.ourMotion[0])
            try: return original_relative(a, parent, obs, motion, track)
            finally: self.range_context = None
        def cached(*args, **kwargs):
            value = original_rnorm(*args, **kwargs)
            if self.range_context is not None:
                a, track, own = self.range_context
                if own:
                    index = next(i for i, t in enumerate(a.lastTrackInfo) if t is track)
                    self.raw.setdefault(a.getFullName(), {})[str(index)] = float(value)
            return value
        cls.makeFriendEnemyRelativeStateObservation, module.calcRNorm = relative, cached

    def install_policy(self, module, kind):
        cls = module.CpuPolicy if kind == 'L50' else module.H4Policy
        original = cls.step
        def step(policy, observation, reward, done, info, name, observation_space, action_space):
            before_obs = typed(observation)
            row = dict(kind='policy', policy_kind=kind, agent=name, time=self.observed_times[name],
                observation_sha256=before_obs, rng_before=rng(),
                hidden_before=typed(getattr(policy, 'hidden', {}).get(name)))
            if kind=='L50': row['cold_model']=policy.model is None
            if kind == 'H4' and self.recorded:
                self.policy_context_h4[name] = dict(flanked_before=name in policy.flanked, margin_km=float(policy.marginKm))
            self.policy_context = row
            try:
                action = original(policy, observation, reward, done, info, name, observation_space, action_space)
                if kind == 'H4' and self.recorded:
                    self.policy_context_h4[name]['flanked_after'] = name in policy.flanked
                row.update(action_sha256=typed(action), hidden_after=typed(getattr(policy, 'hidden', {}).get(name)),
                           rng_after=rng(), done=bool(done), action_is_none=action is None)
                self.common.write(row)
                assert before_obs == typed(observation), 'policy mutated observation'
                assert rng() == row['rng_after'], 'diagnostic consumed RNG'
                return action
            except BaseException:
                self.common.write(dict(kind='policy_failure', evidence=row))
                raise
            finally: self.policy_context = None
        cls.step = step
        if kind == 'L50': self.install_forward(module)

    def install_forward(self, module):
        from logits_check import layout, inspect, hidden_tree, check_hidden_tree
        from ASRCAISim1.plugins.HandyRLUtility.util import map_r
        cls = importlib.import_module(module.__name__+'.R8ContestTorchNNSampleForHandyRL').R8ContestTorchNNSampleForHandyRL
        original = cls.forward
        def forward(model, obs, state, seq_len=None, mask=None):
            row = self.policy_context
            assert row is not None and 'forward' not in row, 'extra/unscoped forward'
            inputs = typed([obs, state, seq_len, mask]); before = rng()
            answer = original(model, obs, state, seq_len, mask)
            after = rng()
            arrays = map_r(obs, lambda x: x.detach().numpy().squeeze(0))
            hidden = map_r(answer['hidden'], lambda x: x.detach().numpy().squeeze(0))
            mapping = layout(arrays, model.action_space, model.model_config, model.entity_embeds)
            hidden_values, _ = check_hidden_tree(hidden_tree(hidden))
            check = inspect(answer['policy'].detach().numpy().squeeze(0).tolist(), mapping, hidden_values)
            row['forward'] = dict(inputs=inputs, output=typed(answer), rng_before=before, rng_after=after,
                                  valid=check['valid'], counts=check['counts'], hidden_elements=check['hidden_elements'])
            if not check['valid']:
                from nn_tree import encode
                self.common.write(dict(kind='invalid_nn', evidence=row['forward'], output_bytes=encode(answer), diagnostics=check))
            assert check['valid'] and check['hidden_elements'] == 512 and sum(check['counts'].values())==37, 'invalid active logits/hidden'
            assert inputs == typed([obs, state, seq_len, mask]), 'forward arguments mutated'
            assert rng() == after, 'NN observer consumed RNG'
            return answer
        cls.forward = forward
