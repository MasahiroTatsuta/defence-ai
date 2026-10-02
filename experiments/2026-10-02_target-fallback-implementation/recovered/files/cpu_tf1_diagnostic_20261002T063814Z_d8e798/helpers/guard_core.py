"""観測済み味方情報だけを使う、チーム内で1つの帰投担当状態。標準ライブラリのみ。"""
import math


class Guard:
    def __init__(self,enter=120000.,leave=90000.):
        assert 0<leave<enter
        self.enter,self.leave=enter,leave
        self.reset()

    def reset(self):
        self.owner=None;self.time=None;self.plan=None

    def decide(self,views,time):
        if self.time is not None and time<self.time:raise ValueError('time reversed without reset')
        if self.time==time:return self.plan
        current=sorted((v for v in views if v['time']==time),key=lambda v:v['parent'])
        if not current:raise ValueError('no current observation')
        # 固定の先頭Agentの共有情報1つだけを選出に使う。他Agentは独立選出しない。
        view=current[0];friends=view['friends']
        escorts=[n for n,f in friends.items() if f['initial_missiles']==0]
        fighters=[n for n,f in friends.items() if f['initial_missiles']>0]
        if len(escorts)!=1 or len(fighters)!=4:raise ValueError('expected one escort and four fighters')
        escort=friends[escorts[0]]
        if not escort['alive']:raise ValueError('escort unavailable during active action')
        def pos(f):
            p=f['pos']
            if not isinstance(p,list) or len(p)!=3 or not all(math.isfinite(x) for x in p):
                raise ValueError('invalid shared position')
            return p
        ep=pos(escort)
        distances={n:math.dist(pos(friends[n]),ep) for n in fighters if friends[n]['alive']}
        if not distances:raise ValueError('no alive fighters')
        # すべての実行対象の観測に担当機/護衛が存在するかを後段で確認する。
        if self.owner not in distances:self.owner=None
        if self.owner is not None and distances[self.owner]<=self.leave:self.owner=None
        if self.owner is None:
            nearest=min(distances,key=lambda n:(distances[n],n))
            if distances[nearest]>self.enter:self.owner=nearest
        self.time=time
        self.plan=dict(owner=self.owner,escort=escorts[0],distances=distances,selection_view=view['parent'])
        return self.plan


def turn_index(bearing,table):
    if not math.isfinite(bearing) or not table or not all(math.isfinite(v) for v in table):
        raise ValueError('invalid bearing or turn table')
    wrap=lambda x:math.atan2(math.sin(x),math.cos(x))
    return min(range(len(table)),key=lambda i:(abs(wrap(table[i]-bearing)),i))


def apply_guard(action,view,plan):
    import copy
    result=copy.deepcopy(action)
    if not isinstance(result,(tuple,list)) or len(result)!=1:raise ValueError('single-parent action required')
    if view['parent']!=plan['owner']:return result,'not_owner'
    if plan['escort'] not in view['friends'] or not view['friends'][plan['escort']]['alive']:
        raise ValueError('selected escort missing in owner observation')
    if view['mws_count']>0:return result,'mws_priority'
    if view['mws_count']<0:raise ValueError('MWS unavailable')
    result[0]['turn']=int(turn_index(view['escort_bearing'],view['turn_table']))
    return result,'return_to_escort'
