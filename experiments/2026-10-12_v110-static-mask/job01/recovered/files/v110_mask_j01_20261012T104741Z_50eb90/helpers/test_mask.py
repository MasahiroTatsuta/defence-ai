"""検査の順序・型・文言・特殊入力の委譲・例外時復元を共通検証する。"""
import json
from pathlib import Path
import random
import sys
from static_mask import StaticMaskScope, EXPECTED_AST_SHA256


def outcome(function, mask, src, batch):
    try:
        value = function(mask, src, batch)
        assert value is None
        return ('returned', None)
    except (AssertionError, IndexError, TypeError) as exc:
        return (type(exc).__name__, str(exc))


def cases(functional, tensor_type, factory):
    scope = StaticMaskScope(functional, tensor_type)
    records = []
    class IntSubclass(int):
        pass
    for shape in ((), (2,), (1,), (2, 3), (1, 3), (2, 4), (0, 0)):
        for src, batch in ((3, 2), (4, 1), (IntSubclass(3), 2), (3, True)):
            mask = factory(shape)
            expected = outcome(scope.original, mask, src, batch)
            with scope:
                actual = outcome(functional._check_key_padding_mask, mask, src, batch)
            assert actual == expected, (shape, src, batch, expected, actual)
            assert scope.evidence()['restored']
            records.append(dict(shape=list(shape), src=int(src), batch=int(batch), result=actual))
    class Sentinel(BaseException):
        pass
    for exception in (TimeoutError, RuntimeError, Sentinel):
        try:
            with scope:
                with scope:
                    raise exception()
        except exception:
            pass
        assert scope.evidence()['restored'] and scope.entries == scope.exits
    alien = lambda *a: None
    functional._check_key_padding_mask = alien
    try:
        try:
            with scope:
                raise AssertionError('ここへ到達不可')
        except RuntimeError:
            pass
        assert functional._check_key_padding_mask is alien
    finally:
        functional._check_key_padding_mask = scope.original
    assert scope.static_calls > 0 and scope.fallback_calls > 0
    return dict(status='mask_boundary_checks_passed', cases=records, scope=scope.evidence(),
                exception_restore_types=['TimeoutError', 'RuntimeError', 'BaseException'])


def main():
    assert sys.version_info[:2] == (3, 10)
    import torch
    assert torch.__version__ == '2.7.0+cpu'
    before = (random.getstate(), torch.get_rng_state())
    report = cases(torch.nn.functional, torch.Tensor, lambda shape: torch.empty(shape))
    after = (random.getstate(), torch.get_rng_state())
    report.update(rng_unchanged=before[0] == after[0] and bool(torch.equal(before[1], after[1])),
                  separate_boundary_process=True, model_constructed=False,
                  python_version=list(sys.version_info[:3]), python_executable=sys.executable)
    Path(sys.argv[1]).write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    assert report['rng_unchanged'] and report['scope']['source_sha256'] == EXPECTED_AST_SHA256
    print('28形状/型と例外3種・入れ子・競合・乱数不変を検査、モデル構築なし', flush=True)


if __name__ == '__main__':
    main()
