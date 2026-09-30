"""モデルを未ロードのまま3秒計測へ入れる。以降の全行動も元の計測を維持。"""
import sys
import tracemalloc
from action_timing import ActionTiming


class ColdActionTiming(ActionTiming):
    def __init__(self, original, timeout_error, color):
        super().__init__(original, timeout_error)
        self.color=color
        self.cold_model_verified=False

    def __call__(self,args,time_out):
        if args[-1]==self.color and not self.wall[self.color]:
            policies=[p for p in args[0].values() if hasattr(p,'model_weight')]
            assert len(policies)==1 and policies[0].model is None, '初回計測前にモデルがロードされています'
            assert time_out==3.0 and tracemalloc.is_tracing()
            assert 'torch.fx.experimental.symbolic_shapes' in sys.modules and 'sympy' in sys.modules
            self.cold_model_verified=True
        return super().__call__(args,time_out)
