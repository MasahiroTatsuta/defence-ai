"""破壊時に消えるobservablesではなく、公開メンバーで発射済みかを判別する。"""


def missile_snapshot(asset, native):
    # Asset.killは観測dictをfullName/isAliveだけにする。hasLaunched/launchedTは残る。
    # 値の読取りだけ。control/perceive/乱数/方策入力には触れない。
    if not asset.hasLaunched:
        return None
    obs = asset.observables()
    launched = obs.get('launchedT')
    if launched is None:
        launched = dict(timeSystem='TT', value=float(asset.launchedT.toTT().value))
    return dict(team=asset.getTeam(), alive=bool(asset.isAlive()),
                pos=native(asset.pos()), vel=native(asset.vel()),
                target=obs.get('target'), mode=obs.get('mode'), launched_time=launched)
