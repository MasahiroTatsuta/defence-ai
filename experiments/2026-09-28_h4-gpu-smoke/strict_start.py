"""HandyRLのstrict=False呼出しでも初期重みの欠落/余分キーを拒否する。数学的モデルは同じ。"""
from r8_contest_sample.R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL


class StrictStartModel(R8ContestTorchNNSampleForHandyRL):
    def load_state_dict(self,state_dict,strict=True,assign=False):
        return super().load_state_dict(state_dict,strict=True,assign=assign)
