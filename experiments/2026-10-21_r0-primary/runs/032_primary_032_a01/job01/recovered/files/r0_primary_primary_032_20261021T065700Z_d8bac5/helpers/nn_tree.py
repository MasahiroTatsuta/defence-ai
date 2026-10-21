"""Byte-exact typed evidence; encoding imports NumPy/torch only on Kaggle."""
import base64
import hashlib
import json
import math
import struct


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, allow_nan=False,
                                    sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def encode(value):
    import numpy as np
    import torch
    if isinstance(value, torch.Tensor):
        assert value.device.type == 'cpu'
        array = value.detach().numpy()
        return ['tensor', array.dtype.str, list(array.shape), base64.b64encode(array.tobytes()).decode()]
    if isinstance(value, (np.ndarray, np.generic)):
        assert value.dtype.kind != 'O'
        return ['array', value.dtype.str, list(value.shape), base64.b64encode(value.tobytes()).decode()]
    if isinstance(value, dict):
        assert all(isinstance(k, str) for k in value)
        return ['dict', [[k, encode(value[k])] for k in sorted(value)]]
    if isinstance(value, (list, tuple)):
        return [type(value).__name__, [encode(v) for v in value]]
    if isinstance(value, float):
        return ['float', value.hex()]
    if value is None or type(value) in (str, bool, int):
        return [type(value).__name__, value]
    raise TypeError('unsupported evidence type: '+type(value).__name__)


def arrays(tree):
    tag = tree[0]
    if tag in ('array', 'tensor'):
        _, dtype, shape, data = tree
        assert all(type(n) is int and n >= 0 for n in shape)
        assert dtype in ('<f4', '<f8', '<i8', '<i4', '<u4', '|u1', '|b1')
        size = int(dtype[2:])
        blob = base64.b64decode(data, validate=True)
        assert len(blob) == math.prod(shape)*size
        yield dtype, shape, blob
    elif tag == 'dict':
        assert tree[1] == sorted(tree[1], key=lambda x:x[0])
        assert len({k for k, _ in tree[1]}) == len(tree[1])
        for _, child in tree[1]: yield from arrays(child)
    elif tag in ('list', 'tuple'):
        for child in tree[1]: yield from arrays(child)
    elif tag == 'float':
        assert math.isfinite(float.fromhex(tree[1]))
    else:
        assert tag in ('NoneType', 'str', 'bool', 'int')


def floats(tree):
    answer = []
    for dtype, _, blob in arrays(tree):
        assert dtype in ('<f4', '<f8')
        answer.extend(v[0] for v in struct.iter_unpack('<'+('f' if dtype == '<f4' else 'd'), blob))
    return answer


def squeeze_tensors(tree):
    if tree[0] == 'tensor':
        assert tree[2] and tree[2][0] == 1
        return ['array', tree[1], tree[2][1:], tree[3]]
    if tree[0] == 'dict':return ['dict', [[k,squeeze_tensors(v)] for k,v in tree[1]]]
    if tree[0] in ('tuple','list'):return [tree[0], [squeeze_tensors(v) for v in tree[1]]]
    return tree
