"""疎通の先頭6カードでH4/Initial/自己対戦を両陣営へ接続する。"""
import copy
from r8_contest_models.R8ContestTwoTeamCombatMatchMaker import R8ContestTwoTeamCombatMatchMaker


class H4SmokeMatchMaker(R8ContestTwoTeamCombatMatchMaker):
    def setAgent(self,ret,matchType,worker_index):
        ret=super().setAgent(ret,matchType,worker_index)
        i=getattr(self,'smoke_match_index',0);self.smoke_match_index=i+1
        own,enemy=self.teams
        forced=('H4','H4','Initial','Initial','Self','Self')
        opponent=forced[i] if i<len(forced) else ('H4' if i%4<2 else None)
        if opponent:
            ret[enemy]=dict(Policy='Learner' if opponent=='Self' else opponent,
                Weight=0 if opponent=='Self' else -1,Suffix='_Past_'+enemy if opponent=='Self' else '',MultiPort=False)
        if i%2:ret[own],ret[enemy]=ret[enemy],ret[own]
        # コピー方策のSuffixも実陣営へ合わせ、Learner本人と同じキーにしない。
        for team,info in ret.items():
            if info['Weight']>=0:info['Suffix']='_Past_'+team
        assert sum(v['Policy']=='Learner' and v['Weight']==-1 for v in ret.values())==1
        return copy.deepcopy(ret)
