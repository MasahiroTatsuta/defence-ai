"""G1設計の純粋な幾何/状態参照。Agentへ未接続、stdlibのみ、方位出力まで。"""
from dataclasses import dataclass
import math

PARAMS=dict(orbit_radius_m=10000.,orbit_speed_mps=350.,radial_gain_per_s=.02,
            enter_radius_m=30000.,scan_radius_m=90000.,horizon_s=120.,
            threat_hold_s=15.,pursuit_lead_s=10.,return_enter_m=60000.,return_exit_m=40000.,return_lead_s=15.)


@dataclass(frozen=True)
class Aircraft:
    name:str
    p:tuple
    v:tuple
    ammo:int


def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def norm(a):return math.hypot(*a)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def bearing(v,fallback):return math.atan2(v[1],v[0]) if norm(v)>1e-9 else fallback


def threat(p,v,escort):
    r=sub(p,escort.p);u=sub(v,escort.v);distance=norm(r);a=dot(u,u);b=dot(r,u);radius=PARAMS['enter_radius_m']
    if distance>PARAMS['scan_radius_m']:return None
    if distance<=radius:entry=0.
    else:
        discriminant=b*b-a*(dot(r,r)-radius*radius)
        if a<=1e-9 or b>=0 or discriminant<0:return None
        entry=(-b-math.sqrt(discriminant))/a
        if not 0<=entry<=PARAMS['horizon_s']:return None
    cpa_t=max(0.,min(PARAMS['horizon_s'],-b/a)) if a>1e-9 else 0.
    cpa=norm((r[0]+u[0]*cpa_t,r[1]+u[1]*cpa_t))
    return (entry,cpa,distance,*p[:2],*v[:2])


class MissionSwitch:
    def __init__(self):self.reset()
    def reset(self):
        self.ranking=None;self.mode='GUARD';self.guard=None;self.last_threat=None;self.last_t=None

    def step(self,t,own_name,friends,escort,enemies,own_mws=False):
        # Coordinate frame is common to the own team. Enemy entries have no persistent ID.
        fallback=dict(mode='R0_INVALID',guard=None,bearing=None,intervenes=False,reason='missing_or_nonfinite_legal_input')
        if self.last_t is not None and t<self.last_t:self.reset()
        self.last_t=t
        if escort is None or not friends or len({f.name for f in friends})!=len(friends):return fallback
        if not all(math.isfinite(x) for f in [escort,*friends] for x in (*f.p,*f.v)) or not math.isfinite(t):return fallback
        if own_name not in {f.name for f in friends}:return fallback
        if self.ranking is None:
            if t!=0 or len(friends)!=4:return dict(fallback,reason='no_complete_initial_formation')
            self.ranking=tuple(f.name for f in sorted(friends,key=lambda f:(norm(sub(f.p,escort.p)),f.name)))
        eligible={f.name for f in friends if f.ammo>0};guard=next((n for n in self.ranking if n in eligible),None)
        if guard!=self.guard:self.guard=guard;self.mode='GUARD';self.last_threat=None
        if guard is None:return dict(fallback,mode='R0_NO_ARMED_GUARD',reason='no_armed_friend')
        if own_name!=guard:return dict(mode='R0_ATTACK',guard=guard,bearing=None,intervenes=False,reason='three_attackers')
        if own_mws is None:return dict(mode='R0_UNKNOWN_MWS',guard=guard,bearing=None,intervenes=False,reason='self_warning_not_resolved')
        if own_mws:return dict(mode='R0_EVADE',guard=guard,bearing=None,intervenes=False,reason='preserve_R0_self_MWS_evasion')
        own=next(f for f in friends if f.name==own_name);d=norm(sub(own.p,escort.p))
        if d>PARAMS['return_enter_m']:self.mode='RETURN';self.last_threat=None
        if self.mode=='RETURN' and d<=PARAMS['return_exit_m']:self.mode='GUARD'
        candidates=[]
        for p,v in enemies:
            if not all(math.isfinite(x) for x in (*p,*v)):continue
            risk=threat(p,v,escort)
            if risk is not None:candidates.append((risk,tuple(p),tuple(v)))
        if self.mode!='RETURN':
            if candidates:
                risk,p,v=min(candidates);self.last_threat=(t,p,v);self.mode='INTERCEPT'
            elif self.last_threat is None or t-self.last_threat[0]>PARAMS['threat_hold_s']:
                self.mode='GUARD';self.last_threat=None
        default=bearing(own.v,0.)
        if self.mode=='INTERCEPT':
            seen,p,v=self.last_threat;lead=t-seen+PARAMS['pursuit_lead_s']
            desired=(p[0]+v[0]*lead-own.p[0],p[1]+v[1]*lead-own.p[1])
        elif self.mode=='RETURN':
            desired=(escort.p[0]+escort.v[0]*PARAMS['return_lead_s']-own.p[0],escort.p[1]+escort.v[1]*PARAMS['return_lead_s']-own.p[1])
        else:
            radial=sub(own.p,escort.p);length=norm(radial)
            u=(radial[0]/length,radial[1]/length) if length>1e-9 else (1.,0.)
            gain=PARAMS['radial_gain_per_s']*(PARAMS['orbit_radius_m']-length)
            desired=(escort.v[0]+gain*u[0]-PARAMS['orbit_speed_mps']*u[1],escort.v[1]+gain*u[1]+PARAMS['orbit_speed_mps']*u[0])
        return dict(mode=self.mode,guard=guard,bearing=bearing(desired,default),intervenes=True,
                    escort_planar_distance_m=d,threat_candidates=len(candidates),reason='geometry_reference_not_native_action')
