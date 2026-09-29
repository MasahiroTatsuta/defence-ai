"""既存相手構成とH4半分の比較。各カードの配置乱数・陣営を事前固定する。"""
import copy
import numpy as np
from r8_contest_models.R8ContestTwoTeamCombatMatchMaker import R8ContestTwoTeamCombatMatchMaker


class ComparisonMatchMaker(R8ContestTwoTeamCombatMatchMaker):
    def makeNextMatch(self,matchType,worker_index):
        i=getattr(self,'comparison_index',0)
        seed=int(self.config['comparison_seed'])+i
        state=np.random.get_state();rng=self.random
        try:
            np.random.seed(seed);self.random=np.random.RandomState(seed)
            card=super().makeNextMatch(matchType,worker_index)
        finally:
            np.random.set_state(state);self.random=rng
        card['comparison']=dict(index=i,seed=seed,mode=self.config['comparison_mode'])
        self.comparison_index=i+1
        return card

    def setAgent(self,ret,matchType,worker_index):
        # H4へ置換するカードでも元の選択を実行し、配置生成への乱数消費を揃える。
        ret=super().setAgent(ret,matchType,worker_index)
        i=getattr(self,'comparison_index',0)
        mode=self.config['comparison_mode'];assert mode in ('control','h4_half')
        own,enemy=self.teams
        if mode=='h4_half' and i%4<2:
            ret[enemy]=dict(Policy='H4',Weight=-1,Suffix='',MultiPort=False)
        if i%2:ret[own],ret[enemy]=ret[enemy],ret[own]
        for team,info in ret.items():
            if info['Weight']>=0:info['Suffix']='_Past_'+team
        assert sum(info['Policy']=='Learner' and info['Weight']==-1 for info in ret.values())==1
        return copy.deepcopy(ret)
