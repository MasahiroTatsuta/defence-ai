"""RNG-neutral snapshots. NumPy/torch imports occur only on Kaggle."""
import hashlib
import json
import pickle
import random


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def fingerprint(value):
    """Preserve array dtypes/shape and exact bytes, without lossy JSON floats."""
    import numpy as np
    def encode(x):
        if isinstance(x, np.ndarray):
            assert x.dtype.kind != 'O'
            return ['array', x.dtype.str, list(x.shape), x.tobytes().hex()]
        if isinstance(x, np.generic):
            return ['numpy_scalar', x.dtype.str, x.tobytes().hex()]
        if isinstance(x, dict):
            assert all(isinstance(k, str) for k in x)
            return ['dict', [[k, encode(x[k])] for k in sorted(x)]]
        if isinstance(x, (list, tuple)):
            return [type(x).__name__, [encode(y) for y in x]]
        if isinstance(x, float):
            return ['float', x.hex()]
        if x is None or isinstance(x, (str, bool, int)):
            return [type(x).__name__, x]
        raise TypeError('unsupported fingerprint type: ' + type(x).__name__)
    return sha_bytes(json.dumps(encode(value), ensure_ascii=False, allow_nan=False).encode())


def rng_state():
    import numpy as np
    import torch
    return dict(python=random.getstate(), numpy=np.random.get_state(), torch=torch.get_rng_state().numpy().copy())


def restore_rng(state):
    import numpy as np
    import torch
    random.setstate(state['python'])
    np.random.set_state(state['numpy'])
    torch.set_rng_state(torch.from_numpy(state['torch'].copy()))


def pack(value):
    return pickle.dumps(value, protocol=4)


def unpack_checked(blob, expected_sha256):
    assert sha_bytes(blob) == expected_sha256, 'snapshot SHA mismatch before loading private captured data'
    return pickle.loads(blob)
