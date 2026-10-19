"""報酬原式の順序を保つ照合台帳。シミュレータ/NumPy/Torchに依存しない。"""
from collections import defaultdict
from decimal import Decimal, localcontext
import math


def finite(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError('nonfinite reward')
    return value


def same(actual, expected, label):
    a, b = {str(k): finite(v) for k, v in actual.items()}, {str(k): finite(v) for k, v in expected.items()}
    if a != b:
        raise ValueError('reward replay differs: ' + label)


class Ledger:
    def __init__(self, model, team_reward, targets, reward, total, emit):
        self.model, self.team_reward, self.targets, self.emit = model, team_reward, list(targets), emit
        self.reward, self.total = dict(reward), dict(total)
        if any(finite(v) != 0 for v in [*self.reward.values(), *self.total.values()]):
            raise ValueError('fresh zero reward ledger required')
        self.cumulative = defaultdict(lambda: defaultdict(Decimal))
        self.delivered = defaultdict(lambda: defaultdict(Decimal))
        self.operations = 0
        self.scale = 1.

    def begin(self, reward, total):
        same(total, self.total, 'step begin total')
        if set(reward) != set(self.reward):
            raise ValueError('reward key set changed during reset')
        # native Reward::onStepBeginのリセットだけを許す。
        for key, value in reward.items():
            if key not in self.reward or finite(value) not in (0., self.reward[key]):
                raise ValueError('unexpected reset or reward mutation')
        self.reward = dict(reward)

    def add(self, key, operand, operation, label, before=None, after=None):
        key, operand = str(key), finite(operand)
        current = finite(self.reward[key])
        if before is not None and finite(before) != current:
            raise ValueError('unrecorded reward write')
        if operation not in ('+', '-'):
            raise ValueError('unsupported reward operation')
        result = current + operand if operation == '+' else current - operand
        if after is not None and finite(after) != result:
            raise ValueError('original reward arithmetic differs')
        self.reward[key] = finite(result)
        self.operations += 1
        self.scale = max(self.scale, abs(current), abs(result), abs(operand))
        with localcontext() as ctx:
            ctx.prec = 80
            signed = Decimal.from_float(operand) * (1 if operation == '+' else -1)
            self.cumulative[key][label] += signed
        return result

    def check_reward(self, actual):
        same(actual, self.reward, self.model)

    def end(self, reward, total, actors, when):
        """Reward::onStepEndの実順序・非同期TeamReward配賦を再生する。"""
        if self.team_reward:
            for team in self.targets:
                self.total[team] += self.reward[team]
            for name, team in actors:
                if team in self.reward:
                    self.reward[name] = self.total[team] - self.total[name]
                    self.total[name] = self.total[team]
        else:
            for name, _ in actors:
                if name in self.reward:
                    self.total[name] += self.reward[name]
        same(reward, self.reward, self.model + ' step reward')
        same(total, self.total, self.model + ' cumulative reward')
        for name, team in actors:
            source = team if self.team_reward else name
            if source not in self.cumulative:
                self.cumulative[source]  # 正常なゼロ報酬も記録する。
            if name not in self.reward:
                continue
            with localcontext() as ctx:
                ctx.prec = 80
                bank = self.cumulative[source]
                terms = {k: bank[k] - self.delivered[name][k] for k in bank}
                observed = Decimal.from_float(finite(self.reward[name]))
                rounding = observed - sum(terms.values(), Decimal(0))
                # 原式の順序再生は上で完全一致。項目をまとめた表示の丸めだけを別記する。
                bound = Decimal.from_float(math.ulp(self.scale)) * max(1, self.operations) * 16
                if abs(rounding) > bound:
                    raise ValueError('term allocation exceeds floating arithmetic bound')
                self.emit(dict(model=self.model, agent=name, team=team, time=when,
                               reward=float(observed), terms={k: str(v) for k, v in terms.items()},
                               arithmetic_rounding=str(rounding), rounding_bound=str(bound),
                               arithmetic_scale=self.scale, arithmetic_operations=self.operations,
                               total_reward=finite(self.total[name]), ordered_replay_equal=True))
                self.delivered[name] = defaultdict(Decimal, dict(bank))


def returns(rows, gamma=.997):
    """実env.step順でreturnを算出。時間で割り直さず、欠損を0補完しない。"""
    if not rows or not 0 <= gamma <= 1:
        raise ValueError('finite complete episode required')
    result, value = [], 0.
    for row in reversed(rows):
        value = finite(row['reward']) + gamma * value
        result.append(value)
    return list(reversed(result))
