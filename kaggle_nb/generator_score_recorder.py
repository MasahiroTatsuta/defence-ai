"""実Generatorの戻り値だけを記録する。重い依存はKaggle実行時に注入する。"""
import time


class GenerationRecorder:
    def __init__(self, environment, *, stream, truth, typed, rng, summarize, progress):
        self.env, self.stream, self.truth = environment, stream, truth
        self.typed, self.rng, self.summarize, self.progress = typed, rng, summarize, progress
        self.player = None
        self.pending = {}
        self.steps = 0
        self.calls = {}
        self.max_action_seconds = 0.0
        self.factory_plus_first_seconds = 0.0
        self.first_policies = set()
        self.last_progress = time.monotonic()

    def attach(self):
        env = self.env
        original_reset, original_obs = env.reset, env.observation
        original_step, original_reward = env.step, env.reward

        def reset(*args, **kwargs):
            result = original_reset(*args, **kwargs)
            if result:
                return result
            self.truth.reset(env.env.manager, env.env.matchInfo)
            self.stream.write(dict(kind="reset_rng", rng=self.rng()))
            return result

        def observation(player=None):
            value = original_obs(player)
            self.player = player
            self.stream.write(dict(kind="observation", player=player, sha256=self.typed(value)))
            return value

        def step(actions):
            self.stream.write(dict(kind="actions", index=self.steps, sha256=self.typed_keys(actions)))
            when = float(env.env.manager.getElapsedTime())
            result = original_step(actions)
            self.truth.step(env.env.manager, actions, when)
            self.stream.write(dict(kind="control", index=self.steps, action_sha256=self.typed_keys(actions)))
            self.stream.write(dict(kind="step_return", index=self.steps, sha256=self.typed(result)))
            self.stream.write(dict(kind="after_step_rng", index=self.steps, rng=self.rng()))
            self.steps += 1
            if time.monotonic() - self.last_progress >= 30:
                self.progress(self.steps, float(env.env.manager.getElapsedTime()))
                self.last_progress = time.monotonic()
            return result

        def reward():
            value = original_reward()
            self.stream.write(dict(kind="policy_reward", index=self.steps, sha256=self.typed_keys(value)))
            return value

        env.reset, env.observation, env.step, env.reward = reset, observation, step, reward
        return self

    def typed_keys(self, value):
        # NN encoderは文字列keyの辞書だけを受ける。player辞書の型を明示して保持する。
        return self.typed([[type(k).__name__, str(k), v] for k, v in value.items()])

    def model(self, original, policy, *, factory_seconds):
        recorder = self

        class RecordedModel:
            def __getattr__(self, name):
                return getattr(original, name)

            def inference(self, observation, hidden, **kwargs):
                player = recorder.player
                if player is None or recorder.env.policy_map[player] != policy or player in recorder.pending:
                    raise ValueError("Generator observation/inferenceの対応が不正")
                started = time.perf_counter()
                before = recorder.rng()
                is_nn = policy == "Learner"
                inputs = recorder.typed([observation, hidden]) if is_nn else recorder.typed(observation)
                hidden_before = recorder.typed(hidden) if is_nn else None
                result = original.inference(observation, hidden, **kwargs)  # 既存forwardはこの1回だけ
                after = recorder.rng()
                item = dict(player=player, policy=policy, started=started,
                            observation_sha256=recorder.typed(observation), rng_before=before,
                            hidden_before=hidden_before)
                if is_nn:
                    summary = recorder.summarize(result)
                    item.update(hidden_after=recorder.typed(result.get("hidden")),
                                forward=dict(inputs=inputs, output=recorder.typed(result),
                                             rng_before=before, rng_after=after, **summary))
                recorder.pending[player] = item
                recorder.calls[policy] = recorder.calls.get(policy, 0) + 1
                return result

            def get_action_dist(self, *args, **kwargs):
                distribution = original.get_action_dist(*args, **kwargs)
                player = recorder.player
                if player not in recorder.pending:
                    raise ValueError("inference前のdistribution取得")

                class RecordedDistribution:
                    def __getattr__(self, name):
                        return getattr(distribution, name)

                    def sample(self, *args, **kwargs):
                        action = distribution.sample(*args, **kwargs)  # 再sampleしない
                        item = recorder.pending.pop(player)
                        elapsed = time.perf_counter() - item.pop("started")
                        recorder.max_action_seconds = max(recorder.max_action_seconds, elapsed)
                        if policy not in recorder.first_policies:
                            recorder.factory_plus_first_seconds = max(
                                recorder.factory_plus_first_seconds, factory_seconds + elapsed)
                            recorder.first_policies.add(policy)
                        item.update(kind="policy", done=False, policy_kind="L50" if policy == "Learner" else "H4",
                                    action_sha256=recorder.typed(action), rng_after=recorder.rng())
                        recorder.stream.write(item)
                        return action

                    def log_prob(self, action, *args, **kwargs):
                        result = distribution.log_prob(action, *args, **kwargs)
                        recorder.stream.write(dict(kind="selected_prob", player=player,
                                                   sha256=recorder.typed(result)))
                        return result

                return RecordedDistribution()

        return RecordedModel()

    def finish(self):
        if self.pending or self.steps < 1 or set(self.calls) != {"Learner", "H4"}:
            raise ValueError("実Generatorの記録が未完了")
        return dict(steps=self.steps, inference_calls=self.calls,
                    max_action_seconds=self.max_action_seconds,
                    factory_plus_first_seconds=self.factory_plus_first_seconds,
                    extra_forward_calls=0, extra_sample_calls=0)
