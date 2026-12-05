"""S1（突破役）の純粋な幾何/状態参照。stdlibのみ、方位出力まで。
入力は自軍の合法観測（自チーム座標系の味方位置・速度・残弾、自軍護衛、観測航跡の位置・速度、自機MWSの有無）と公開ルールだけ。
相手護衛の真値・航跡ID・IRST元順序・内部オブジェクトは使わない。設計: experiments/2026-11-14_s1-design/design.md"""
from dataclasses import dataclass
import math

PARAMS=dict(
    # 公開ルール/配布設定：相手護衛は自チーム系 x=+120km の南北±100km線分を半径5kmで周回、高度10000m
    capsule_center_x_m=120000.,capsule_half_length_m=100000.,capsule_radius_m=5000.,capsule_step_m=250.,
    # 相手護衛の航跡判定（位置・高度・水平速度）
    escort_x_min_m=105000.,escort_x_max_m=155000.,escort_alt_m=10000.,escort_alt_tol_m=500.,
    escort_speed_min_mps=180.,escort_speed_max_mps=330.,
    # 会合点の反復
    intercept_min_speed_mps=300.,intercept_iterations=4,
    # 未探知時の目標（x固定、yは自機のyを制限）
    search_y_limit_m=100000.)


@dataclass(frozen=True)
class Aircraft:
    name:str
    p:tuple
    v:tuple
    ammo:int


def _h(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])


class Capsule:
    """反時計回りの弧長u→位置。cxは中心線のx。"""
    def __init__(self,cx=None):
        P=PARAMS;self.cx=P['capsule_center_x_m'] if cx is None else cx
        self.H=P['capsule_half_length_m'];self.R=P['capsule_radius_m']
        self.LEG=2*self.H;self.ARC=math.pi*self.R;self.LOOP=2*self.LEG+2*self.ARC
        self.N=int(self.LOOP/P['capsule_step_m']);self.STEP=self.LOOP/self.N

    def point(self,u):
        cx,H,R,LEG,ARC=self.cx,self.H,self.R,self.LEG,self.ARC
        u%=self.LOOP
        if u<LEG:return (cx+R,-H+u),(0.,1.)
        u-=LEG
        if u<ARC:
            a=u/R;return (cx+R*math.cos(a),H+R*math.sin(a)),(-math.sin(a),math.cos(a))
        u-=ARC
        if u<LEG:return (cx-R,H-u),(0.,-1.)
        u-=LEG;a=math.pi+u/R;return (cx+R*math.cos(a),-H+R*math.sin(a)),(-math.sin(a),math.cos(a))

    def locate(self,p,v):
        """最も近く進行方向が合う軌道点。戻り値(弧長u, 向きs=+1反時計/-1時計, 軌道からの距離)。"""
        best=None;sp=math.hypot(v[0],v[1])
        for i in range(self.N):
            u=i*self.STEP;q,tg=self.point(u);d=math.hypot(p[0]-q[0],p[1]-q[1])
            al=(v[0]*tg[0]+v[1]*tg[1])/sp if sp>1e-9 else 0.
            s=1 if al>=0 else -1;cost=d+2000.*(1-abs(al))
            if best is None or cost<best[0]:best=(cost,u,s,d)
        return best[1],best[2],best[3]


def is_escort_track(p,v):
    P=PARAMS;sp=math.hypot(v[0],v[1])
    return (P['escort_x_min_m']<=p[0]<=P['escort_x_max_m'] and abs(-p[2]-P['escort_alt_m'])<=P['escort_alt_tol_m']
            and P['escort_speed_min_mps']<=sp<=P['escort_speed_max_mps'])


class StrikerSwitch:
    def __init__(self,strikers):
        assert strikers in (1,2)
        self.strikers=strikers;self.capsule=Capsule();self.reset()

    def reset(self):
        self.ranking=None;self.memory=None;self.last_t=None

    def escort_at(self,t):
        """記憶した相手護衛の観測を時刻tへ軌道に沿って進める。"""
        seen,u,s,sp=self.memory
        return self.capsule.point(u+s*sp*(t-seen))[0]

    def _update_memory(self,t,enemies):
        cands=[(p,v) for p,v in enemies if all(math.isfinite(x) for x in (*p,*v)) and is_escort_track(p,v)]
        if not cands:return 0
        if self.memory is not None and self.memory[0]<t:
            ref=self.escort_at(t);p,v=min(cands,key=lambda c:(_h(c[0],ref),c[0],c[1]))
        elif self.memory is not None and self.memory[0]==t:
            return len(cands)  # 同時刻の別機体呼出しでは更新しない（4機で同じ記憶を共有するため）
        else:
            p,v=min(cands,key=lambda c:(self.capsule.locate(c[0],c[1])[2],c[0],c[1]))
        u,s,_=self.capsule.locate(p,v);self.memory=(t,u,s,math.hypot(v[0],v[1]))
        return len(cands)

    def step(self,t,own_name,friends,escort,enemies,own_mws=False):
        fallback=dict(mode='R0_INVALID',strikers=None,bearing=None,intervenes=False,reason='missing_or_nonfinite_legal_input')
        if not math.isfinite(t):return fallback
        if self.last_t is not None and t<self.last_t:self.reset()
        self.last_t=t
        if escort is None or not friends or len({f.name for f in friends})!=len(friends):return fallback
        if not all(math.isfinite(x) for f in [escort,*friends] for x in (*f.p,*f.v)):return fallback
        if own_name not in {f.name for f in friends}:return fallback
        if self.ranking is None:
            if t!=0 or len(friends)!=4:return dict(fallback,reason='no_complete_initial_formation')
            self.ranking=tuple(f.name for f in sorted(friends,key=lambda f:(-f.p[0],f.name)))
        n_tracks=self._update_memory(t,enemies)
        eligible={f.name for f in friends if f.ammo>0}
        strikers=tuple(n for n in self.ranking if n in eligible)[:self.strikers]
        if own_name not in strikers:
            return dict(mode='R0_SUPPORT',strikers=strikers,bearing=None,intervenes=False,reason='not_striker')
        if own_mws is None:return dict(mode='R0_UNKNOWN_MWS',strikers=strikers,bearing=None,intervenes=False,reason='self_warning_not_resolved')
        if own_mws:return dict(mode='R0_EVADE',strikers=strikers,bearing=None,intervenes=False,reason='preserve_R0_self_MWS_evasion')
        own=next(f for f in friends if f.name==own_name)
        if self.memory is None:
            lim=PARAMS['search_y_limit_m'];target=(PARAMS['capsule_center_x_m'],max(-lim,min(lim,own.p[1])));mode='SEARCH';tau=None
        else:
            speed=max(math.hypot(own.v[0],own.v[1]),PARAMS['intercept_min_speed_mps'])
            target=self.escort_at(t);tau=0.
            for _ in range(PARAMS['intercept_iterations']):
                tau=_h(own.p,target)/speed;target=self.escort_at(t+tau)
            mode='STRIKE'
        desired=(target[0]-own.p[0],target[1]-own.p[1])
        if math.hypot(*desired)<=1e-9:return dict(fallback,reason='degenerate_direction')
        return dict(mode=mode,strikers=strikers,bearing=math.atan2(desired[1],desired[0]),intervenes=True,
                    target=target,tau=tau,escort_tracks=n_tracks,memory_age=None if self.memory is None else t-self.memory[0],
                    reason='geometry_reference_not_native_action')
