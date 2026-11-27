"""verify.same_probe_report：変換誤差の見積もりのHost(macOS)とKaggle(Linux)の差は、方位の再現許容2e-12＋1e-14まで許す。
誤差そのものの上限（2e-11／5e-7）、他項目の完全一致、非有限値、最後の行動誤差の1e-14は従来どおり拒否する。"""
from verify import same_probe_report


def raises(h, s):
    try:
        same_probe_report(h, s)
    except AssertionError:
        return True
    return False


def main():
    base = dict(a=1, max_body_conversion_error=4.440892098500626e-16, max_actual_last_action_error=1e-9)
    assert not raises(dict(base, max_body_conversion_error=2.398081733190338e-14), base)  # exploration_2 J02_U08 B26 Blue D2 の実測
    assert not raises(dict(base, max_body_conversion_error=1.3912482277333993e-15), base)  # S2 exploration_0 の実測
    assert raises(dict(base, max_body_conversion_error=3e-12), base)  # 方位の許容を超える差
    assert raises(dict(base, max_actual_last_action_error=1e-9 + 2e-14), base)  # 最後の行動誤差は1e-14のまま
    assert raises(dict(base, max_body_conversion_error=3e-11), dict(base, max_body_conversion_error=3e-11))
    assert raises(dict(base, max_actual_last_action_error=6e-7), dict(base, max_actual_last_action_error=6e-7))
    assert raises(dict(base, a=2), base) and raises(dict(base, b=1), base)
    assert raises(dict(base, max_body_conversion_error=float('nan')), base)
    print('tolerance test passed: 2.4e-14 accepted; 3e-12 gap, last-action 2e-14, limits, other keys, NaN rejected')


if __name__ == '__main__':
    main()
