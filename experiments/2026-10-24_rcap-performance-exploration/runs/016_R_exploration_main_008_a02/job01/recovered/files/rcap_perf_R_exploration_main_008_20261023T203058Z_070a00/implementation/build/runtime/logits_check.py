"""Frozen model mask correspondence and byte-exact logits; stdlib checks on Mac."""
import base64
import hashlib
import json
import math
import struct


def layout(observation, action_space, config, entity_keys):
    """Match the frozen model's Tuple/Dict iteration, never an assumed key order."""
    assert 'parent' in entity_keys, 'unsupported non-parent actor'
    parents = action_space.spaces
    assert len(parents) == len(observation['parent'])
    heads, forbidden, slots = [], [], []
    for parent, space in enumerate(parents):
        assert list(space.spaces) == list(parents[0].spaces)
        for key, discrete in space.spaces.items():
            assert type(discrete).__name__ == 'Discrete', 'unsupported action distribution'
            size = int(discrete.n)
            assert size > 0
            masked = [False] * size
            source = 'unmasked'
            if key == 'target' and 'enemy' in entity_keys:
                assert size == 1 + len(observation['enemy'])
                if config['actor'][key].get('apply_mask', True):
                    mask = observation.get('observation_mask', {}).get('enemy', [1] * (size - 1))
                    assert len(mask) == size - 1
                    masked = [False] + [value != 1 for value in mask]
                    source = 'dummy_plus_enemy_observation_mask'
            elif ('action_mask' in observation and key in observation['action_mask'][0]
                  and config['actor'][key].get('apply_mask', True)):
                assert len(observation['action_mask']) == len(parents)
                mask = list(observation['action_mask'][parent][key])
                assert len(mask) == size
                # The frozen torch.where(sum(mask)==0,1,mask) fallback is intentional.
                masked = [False] * size if sum(mask) == 0 else [value != 1 for value in mask]
                source = 'action_mask_all_zero_fallback' if sum(mask) == 0 else 'action_mask'
            assert not all(masked), 'head has no valid action'
            heads.append(dict(parent=parent, head=key, start=len(forbidden), size=size, mask_source=source))
            forbidden.extend(bool(value) for value in masked)
            slots.extend(dict(parent=parent, head=key, slot=i) for i in range(size))
    return dict(heads=heads, forbidden=forbidden, slots=slots)


def inspect(values, mapping, hidden_values):
    assert len(values) == len(mapping['forbidden']) == len(mapping['slots']), 'logits/mask length mismatch'
    bad, locations = [], []
    counts = dict(finite=0, nan=0, positive_inf=0, negative_inf=0)
    for index, (value, forbidden) in enumerate(zip(values, mapping['forbidden'])):
        kind = ('nan' if math.isnan(value) else 'positive_inf' if value == math.inf
                else 'negative_inf' if value == -math.inf else 'finite')
        counts[kind] += 1
        if kind != 'finite':
            locations.append(dict(index=index, kind=kind, forbidden=forbidden, **mapping['slots'][index]))
        if kind in ('nan', 'positive_inf') or (kind == 'negative_inf' and not forbidden):
            bad.append(dict(index=index, reason=kind))
        elif forbidden and kind != 'negative_inf':
            bad.append(dict(index=index, reason='frozen_mask_not_applied'))
    hidden_bad = [i for i, v in enumerate(hidden_values) if not math.isfinite(v)]
    return dict(valid=not bad and not hidden_bad, counts=counts, nonfinite_slots=locations,
                errors=bad, hidden_finite=not hidden_bad, hidden_elements=len(hidden_values),
                hidden_nonfinite_indices=hidden_bad, layout=mapping)


def encode_array(array):
    blob = array.tobytes(order='C')
    result = dict(encoding='ndarray_c_bytes_base64_v1', dtype=array.dtype.str, shape=list(array.shape),
                  bytes_base64=base64.b64encode(blob).decode('ascii'), bytes_sha256=hashlib.sha256(blob).hexdigest())
    values, fingerprint = decode_array(result)
    assert len(values) == array.size
    return result


def decode_array(encoded):
    """Independent IEEE float decoding and the snapshot_core array fingerprint."""
    assert encoded['encoding'] == 'ndarray_c_bytes_base64_v1'
    dtype, shape = encoded['dtype'], encoded['shape']
    assert dtype in ('<f4', '>f4', '<f8', '>f8'), 'unsupported logits dtype'
    assert all(type(n) is int and n >= 0 for n in shape)
    blob = base64.b64decode(encoded['bytes_base64'], validate=True)
    assert hashlib.sha256(blob).hexdigest() == encoded['bytes_sha256'], 'logits byte SHA mismatch'
    assert len(blob) == math.prod(shape) * int(dtype[2:])
    values = [v[0] for v in struct.iter_unpack(dtype[0] + ('f' if dtype[2:] == '4' else 'd'), blob)]
    typed = ['array', dtype, shape, blob.hex()]
    fingerprint = hashlib.sha256(json.dumps(typed, ensure_ascii=False, allow_nan=False).encode()).hexdigest()
    return values, fingerprint


def hidden_tree(value):
    """Exact snapshot_core representation, imports NumPy only during Kaggle inference."""
    import numpy as np
    if isinstance(value, np.ndarray):
        assert value.dtype.kind != 'O'
        return ['array', value.dtype.str, list(value.shape), value.tobytes().hex()]
    if isinstance(value, dict):
        return ['dict', [[k, hidden_tree(value[k])] for k in sorted(value)]]
    if isinstance(value, (list, tuple)):
        return [type(value).__name__, [hidden_tree(v) for v in value]]
    if value is None: return ['NoneType', None]
    raise TypeError('unsupported hidden type')


def check_hidden_tree(tree):
    def values(node):
        if node[0] == 'array':
            _,dtype,shape,hex_bytes = node
            blob = bytes.fromhex(hex_bytes)
            encoded = dict(encoding='ndarray_c_bytes_base64_v1',dtype=dtype,shape=shape,
                           bytes_base64=base64.b64encode(blob).decode(),bytes_sha256=hashlib.sha256(blob).hexdigest())
            return decode_array(encoded)[0]
        if node[0] == 'dict':
            assert node[1] == sorted(node[1], key=lambda item:item[0])
            return [x for _,v in node[1] for x in values(v)]
        if node[0] in ('list','tuple'): return [x for v in node[1] for x in values(v)]
        assert node == ['NoneType',None]
        return []
    flat = values(tree)
    fingerprint = hashlib.sha256(json.dumps(tree, ensure_ascii=False, allow_nan=False).encode()).hexdigest()
    return flat, fingerprint
