"""残り3条件。固定B26の提出Policy内部を観測し、外側に推論・抽選を足さない。"""
import time
from kaggle_nb.generator_score_recorder import GenerationRecorder


class RestGenerationRecorder(GenerationRecorder):
    def __init__(self, *args, opponent, **kwargs):
        super().__init__(*args, **kwargs)
        if opponent not in ("H4", "B26"):
            raise ValueError("未固定の相手")
        self.opponent = opponent
        self.frozen_forward_calls = self.frozen_factories = self.frozen_resets = 0
        self.frozen_hooks = None

    def attach(self):
        super().attach()
        observed = self.env.observation

        def observation(player=None):
            answer = observed(player)
            if self.frozen_hooks is not None and self.env.policy_map[player] == "FrozenL50":
                name, _ = self.env.player_list[player]
                self.frozen_hooks.observed_times[name] = float(self.env.env.manager.getElapsedTime())
            return answer

        self.env.observation = observation
        return self

    def frozen_factory(self, module, *, hooks_class, check_loaded_state):
        """既存NativeHooksの提出Policy/forward観測を使用。戻り値・引数を変更しない。"""
        recorder = self

        class Bridge:
            def write(self, row):
                if row.get("kind") == "policy":
                    if row.get("done") or "forward" not in row:
                        raise ValueError("固定B26の実forward記録がない")
                    row = dict(row, policy="FrozenL50", player=recorder.player)
                    recorder.frozen_forward_calls += 1
                recorder.stream.write(row)

        # install_policyはmoduleのclassの関数だけを包む。ファイル・重みは書き換えない。
        self.frozen_hooks = hooks_class(False, Bridge(), None)
        self.frozen_hooks.install_policy(module, "L50")
        original_factory = module.getUserPolicy

        def factory(*args, **kwargs):
            if recorder.frozen_factories:
                raise ValueError("B26 Policyは1陣営1個")
            started = time.perf_counter()
            policy = original_factory(*args, **kwargs)
            elapsed_factory = time.perf_counter() - started
            recorder.frozen_factories += 1
            if policy.model is not None:
                raise ValueError("固定Policyをwarmupしない")
            first = True

            class ObservedPolicy:
                def __getattr__(self, name):
                    return getattr(policy, name)

                def reset(self, *args, **kwargs):
                    if recorder.frozen_resets:
                        raise ValueError("1episodeでPolicy resetを重複しない")
                    result = policy.reset(*args, **kwargs)
                    recorder.frozen_resets += 1
                    return result

                def step(self, *args, **kwargs):
                    nonlocal first
                    p = recorder.player
                    if p is None or recorder.env.policy_map[p] != "FrozenL50":
                        raise ValueError("固定Policyとplayerの対応が不正")
                    before = recorder.frozen_forward_calls
                    started = time.perf_counter()
                    answer = policy.step(*args, **kwargs)
                    if recorder.frozen_forward_calls != before + 1:
                        raise ValueError("固定PolicyのNNが1回以外")
                    if first:
                        check_loaded_state(policy.model)
                    elapsed = time.perf_counter() - started
                    recorder.max_action_seconds = max(recorder.max_action_seconds, elapsed)
                    if first:
                        recorder.factory_plus_first_seconds = max(
                            recorder.factory_plus_first_seconds, elapsed_factory + elapsed)
                        first = False
                    recorder.calls["FrozenL50"] = recorder.calls.get("FrozenL50", 0) + 1
                    return answer

            return ObservedPolicy()

        return factory

    def finish(self):
        expected = {"Learner", "H4" if self.opponent == "H4" else "FrozenL50"}
        if self.pending or self.steps < 1 or set(self.calls) != expected:
            raise ValueError("残条件Generatorの記録が未完了")
        if self.opponent == "B26" and not (
            self.frozen_factories == self.frozen_resets == 1
            and self.frozen_forward_calls == self.calls["FrozenL50"] > 0
        ):
            raise ValueError("固定B26のfactory/reset/forward対応が不正")
        return dict(steps=self.steps, inference_calls=self.calls,
                    max_action_seconds=self.max_action_seconds,
                    factory_plus_first_seconds=self.factory_plus_first_seconds,
                    frozen_factories=self.frozen_factories, frozen_resets=self.frozen_resets,
                    frozen_forward_calls=self.frozen_forward_calls,
                    extra_forward_calls=0, extra_sample_calls=0)
