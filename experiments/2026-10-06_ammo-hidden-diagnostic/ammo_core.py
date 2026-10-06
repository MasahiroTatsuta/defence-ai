"""Lossless full input trees and a single copied float32 ammo intervention."""
import base64
import copy
import hashlib
import json
import math
import struct


def tree(value):
    import numpy as np
    if isinstance(value, np.ndarray):
        assert value.dtype.kind != 'O'
        return ['array', value.dtype.str, list(value.shape), value.tobytes().hex()]
    if isinstance(value, np.generic):
        return ['numpy_scalar', value.dtype.str, value.tobytes().hex()]
    if isinstance(value, dict):
        assert all(isinstance(k, str) for k in value)
        return ['dict', [[k, tree(value[k])] for k in sorted(value)]]
    if isinstance(value, (tuple, list)):
        return [type(value).__name__, [tree(v) for v in value]]
    if isinstance(value, float):
        return ['float', value.hex()]
    if value is None or isinstance(value, (str, bool, int)):
        return [type(value).__name__, value]
    raise TypeError(type(value).__name__)


def tree_hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def field(value, name):
    assert value[0] == 'dict'
    return dict(value[1])[name]


def verify_tree(node):
    """Mac stdlib: validate all numeric bytes, without unpickling or NumPy."""
    kind = node[0]
    if kind in ('array', 'numpy_scalar'):
        dtype = node[1]
        blob = bytes.fromhex(node[-1])
        fmt = {'f4':'f','f8':'d','i1':'b','i2':'h','i4':'i','i8':'q',
               'u1':'B','u2':'H','u4':'I','u8':'Q','b1':'?'}[dtype[1:]]
        width = struct.calcsize(fmt)
        shape = node[2] if kind == 'array' else []
        assert all(type(n) is int and n >= 0 for n in shape)
        assert len(blob) == width * math.prod(shape)
        values = [v[0] for v in struct.iter_unpack(('<' if dtype[0] == '|' else dtype[0])+fmt, blob)]
        assert all(math.isfinite(v) for v in values)
    elif kind == 'dict':
        keys = [k for k,_ in node[1]]
        assert keys == sorted(set(keys))
        for _,v in node[1]: verify_tree(v)
    elif kind in ('list','tuple'):
        for v in node[1]: verify_tree(v)
    elif kind == 'float': assert math.isfinite(float.fromhex(node[1]))
    else:
        assert kind in ('NoneType','int','bool','str')
        assert type(node[1]).__name__ == kind
    return tree_hash(node)


def parent_values(value):
    parent = field(value, 'parent')
    assert parent[:3] == ['array','<f4',[1,30]]
    return list(struct.unpack('<30f',bytes.fromhex(parent[3])))


def verify_intervention(original, changed, remaining):
    verify_tree(original); verify_tree(changed)
    a,b = field(original,'parent'),field(changed,'parent')
    av,bv = parent_values(original),parent_values(changed)
    assert bv[17] == remaining
    ab,bb = bytes.fromhex(a[3]),bytes.fromhex(b[3])
    assert ab[:68] == bb[:68] and ab[72:] == bb[72:]
    restored = copy.deepcopy(changed)
    field(restored,'parent')[3] = a[3]
    assert restored == original, 'a non-ammo input changed'
    assert (ab == bb) == (av[17] == remaining)
    return av[17] != remaining


def intervene(observation, remaining):
    from snapshot_core import fingerprint
    assert type(remaining) in (int,float) and 0 <= remaining <= 6 and remaining == int(remaining)
    changed = copy.deepcopy(observation)
    parent = changed['parent']
    assert parent.shape == (1,30) and parent.dtype.str == '<f4'
    before = fingerprint(observation)
    parent[0,17] = remaining
    verify_intervention(tree(observation),tree(changed),remaining)
    assert fingerprint(observation) == before, 'mutated original observation'
    return changed
