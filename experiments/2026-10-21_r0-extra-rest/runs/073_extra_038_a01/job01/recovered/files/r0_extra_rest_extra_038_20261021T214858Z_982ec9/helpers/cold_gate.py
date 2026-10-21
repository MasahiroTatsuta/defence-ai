"""初回Policy生成＋最初の公式応答。旧診断上限とは別の事前固定ゲート。"""
import math


def verify(metrics):
    if metrics.get('model_warmup') is not False or metrics.get('includes_first_model_load') is not True:
        raise ValueError('cold execution required')
    if len(metrics['cpu_affinity']) != 4:
        raise ValueError('four CPU affinity slots required')
    factories = metrics['factory_seconds_by_package']
    focal = metrics['card']['color']
    opponent = 'Blue' if focal == 'Red' else 'Red'
    op_package = 'Agents.BenchMark' if metrics['card']['opponent'] == 'BenchMark' else ('H4' if metrics['card']['opponent'] == 'H4' else 'PoolOpponent')
    packages = {focal: 'PoolFocal', opponent: op_package}
    if set(factories) != set(packages.values()):
        raise ValueError('missing/extra Policy factory')
    result = {}
    for color, package in packages.items():
        values = metrics['team_action_seconds'][color]
        created = factories[package]
        if len(created) != 1 or not values:
            raise ValueError('one fresh factory and actions required per team')
        if any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in values + created):
            raise ValueError('invalid timing')
        first = created[0] + values[0]
        if max(values) >= 3.0 or first >= 3.0:
            raise ValueError('official action or factory-plus-first-action exceeds three seconds')
        result[color] = dict(official_max_seconds=max(values), factory_seconds=created[0], cold_first_seconds=first)
    rss = metrics['peak_rss_bytes']
    if type(rss) is not int or not 0 < rss < 7.5 * 1024**3:
        raise ValueError('RSS limit')
    return dict(status='passed', teams=result, legacy_upper_used_for_acceptance=False,
                policy_factory_included=True, action_limit_seconds=3.0, memory_limit_gib=7.5)
