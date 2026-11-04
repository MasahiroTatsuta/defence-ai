"""有界gzipと型/byteを保持するハッシュ。実ライブラリのimportはworker内だけ。"""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import time

LIMIT = 2*1024**3
RESERVE = 16*1024**3


def native(v):
    if callable(v): return native(v())
    if hasattr(v, 'tolist'): return native(v.tolist())
    if isinstance(v, dict): return {str(k): native(x) for k, x in v.items()}
    if isinstance(v, (tuple, list)): return [native(x) for x in v]
    return v


def encoded(v):
    return json.dumps(native(v), ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(v): return hashlib.sha256(encoded(v)).hexdigest()
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def read(path): return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name+'.saving'); tmp.write_bytes(encoded(value)+b'\n'); tmp.replace(path)


def typed(v):
    from nn_tree import encode, digest as typed_digest
    return typed_digest(encode(v))


def rng():
    import random
    import numpy as np
    import torch
    return typed([random.getstate(), np.random.get_state(), torch.get_rng_state()])


class Budget:
    def __init__(self, root, limit=LIMIT, reserve=RESERVE):
        self.root, self.limit, self.reserve, self.used = Path(root), limit, reserve, 0

    def consume(self, size):
        if self.used+size > self.limit: raise RuntimeError('2 GiB diagnostic budget exceeded')
        if shutil.disk_usage(self.root).free < self.reserve: raise RuntimeError('10 GiB free-disk reserve')
        self.used += size


class Stream:
    def __init__(self, path, budget):
        self.path, self.budget = Path(path), budget
        self.file = gzip.open(path, 'xb', compresslevel=1)
        self.hash, self.count, self.size = hashlib.sha256(), 0, 0
        self.seconds = 0.

    def write(self, row):
        started = time.perf_counter()
        line = encoded(row)+b'\n'; self.budget.consume(len(line))
        self.file.write(line); self.file.flush()
        self.hash.update(line); self.count += 1; self.size += len(line)
        self.seconds += time.perf_counter()-started

    def close(self):
        self.file.close()
        return dict(file=self.path.name, rows=self.count, bytes=self.size, sha256=self.hash.hexdigest())


def rows(path):
    with gzip.open(path, 'rt') as f:
        for line in f: yield json.loads(line)
