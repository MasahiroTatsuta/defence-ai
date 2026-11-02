"""Pmix候補の決定論的な試合割当と、固定相手の選択。stdlibのみ。"""
import copy

B26_MODEL_SHA = '94c8437631cb7d545653b844ec237757de614652c1cb79e12246854a75bcb7e9'
C0_MODEL_SHA = '0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d'


def opponent(arm, index):
    if arm not in ('Ctrain', 'Pmix') or type(index) is not int or index < 0:
        raise ValueError('unknown arm or invalid generation index')
    if arm == 'Ctrain':
        return 'H4' if index % 4 < 2 else 'C0'
    return ('H4', 'H4', 'C0', 'C0', 'B26', 'B26', 'B26', 'B26')[index % 8]


def select_binding(env, original, b26_members):
    info = getattr(env, 'pool_info', None)
    if not isinstance(info, dict):
        raise ValueError('missing match provenance')
    expected = opponent(info.get('arm'), info.get('index'))
    if info.get('opponent_kind') != expected:
        raise ValueError('opponent route disagrees with schedule')
    if original.get('package') != 'C0' or original.get('members', {}).get('model.pth') != C0_MODEL_SHA:
        raise ValueError('C0 binding mismatch')
    if b26_members.get('model.pth') != B26_MODEL_SHA:
        raise ValueError('B26 binding mismatch')
    if expected == 'B26':
        return {'package': 'B26', 'members': copy.deepcopy(b26_members)}
    return copy.deepcopy(original)
