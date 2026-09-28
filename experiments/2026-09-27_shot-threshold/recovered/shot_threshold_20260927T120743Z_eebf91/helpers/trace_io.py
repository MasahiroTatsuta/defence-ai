"""診断専用の読取り・逐次保存。方策入力には真値を渡さない。標準ライブラリのみ。"""
import gzip
import hashlib
import json
from pathlib import Path
import re
import time


def native(value):
    if hasattr(value, 'tolist'):
        return native(value.tolist())
    if isinstance(value, dict):
        return {str(k): native(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [native(v) for v in value]
    return value


def encoded(data):
    return json.dumps(native(data), ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode()


def save(path, data):
    path = Path(path)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_bytes(encoded(data)+b'\n')
    tmp.replace(path)


class ReferenceNormalizer:
    """CRSの不透明IDを初出順のラベルへ変換し、参照の共有/変更は保持する。"""
    UUID = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',re.I)

    def __init__(self):
        self.ids = {'00000000-0000-0000-0000-000000000000':'NO_TARGET'}
        self.managers = {}
        self.coordinates = {}

    def normalize(self, value, key=None):
        value = native(value)
        if isinstance(value,dict):
            if (key == 'crs' and set(value) == {'m','e','valid'} and value['valid'] is True
                    and all(isinstance(value[k],str) and self.UUID.fullmatch(value[k]) for k in ('m','e'))):
                manager,entity = value['m'],value['e']
                if manager not in self.managers:
                    self.managers[manager] = f'CRS_MANAGER_{len(self.managers):04d}'
                pair = (manager,entity)
                if pair not in self.coordinates:
                    self.coordinates[pair] = f'CRS_{len(self.coordinates):04d}'
                return dict(m=self.managers[manager],e=self.coordinates[pair],valid=True)
            return {self.ids.get(k,k):self.normalize(value[k],k) for k in sorted(value)}
        if isinstance(value,list):
            return [self.normalize(v) for v in value]
        return self.ids.get(value,value) if isinstance(value,str) else value

    def mapping(self):
        return dict(managers=self.managers,coordinates=[dict(manager=m,entity=e,label=label)
                    for (m,e),label in self.coordinates.items()])


class Recorder:
    def __init__(self, directory, fighter_type, missile_type, limit=128*1024**2):
        self.directory = Path(directory)
        self.fighter_type, self.missile_type = fighter_type, missile_type
        self.stream = gzip.open(self.directory/'trace.jsonl.gz', 'wb', compresslevel=1)
        self.limit, self.bytes, self.frames, self.steps = limit, 0, 0, 0
        self.digest = hashlib.sha256()
        self.seconds = 0.0
        self.normalizer = ReferenceNormalizer()
        self.ids = self.normalizer.ids
        self.initial_hash = None
        self.config_hash = None

    def normalize(self, value):
        return self.normalizer.normalize(value)

    def snapshot(self, manager):
        # Getterだけを使う。Agent/Policyのstep/deploy/controlや乱数には触れない。
        assets = sorted((w() for w in manager.getAssets()), key=lambda a:a.getFullName())
        for asset in assets:
            if isinstance(asset,(self.fighter_type,self.missile_type)):
                identity = str(asset.getUUIDForTrack())
                if identity != '00000000-0000-0000-0000-000000000000':
                    assert identity not in self.ids or self.ids[identity] == asset.getFullName()
                    self.ids[identity] = asset.getFullName()
        fighters, missiles = {}, {}
        for asset in assets:
            name = asset.getFullName()
            if isinstance(asset, self.fighter_type):
                obs = asset.observables()
                fighters[name] = dict(team=asset.getTeam(), alive=bool(asset.isAlive()),
                    pos=native(asset.pos()), vel=native(asset.vel()), remaining_missiles=int(asset.remMsls),
                    mws=obs.get('sensor',{}).get('mws'))
            elif isinstance(asset, self.missile_type):
                obs = asset.observables()
                if obs.get('hasLaunched',False):
                    missiles[name] = dict(team=asset.getTeam(), alive=bool(asset.isAlive()),
                        pos=native(asset.pos()), vel=native(asset.vel()),
                        target=obs.get('target'), mode=obs.get('mode'), launched_time=obs.get('launchedT'))
        decisions = {}
        for w in manager.getAgents():
            agent = w()
            obs = agent.observables()
            decisions[agent.getFullName()] = {k:v['decision'] for k,v in obs.items()
                if isinstance(v,dict) and 'decision' in v}
        return self.normalize(dict(time=float(manager.getElapsedTime()), fighters=fighters,
                                   missiles=missiles, decisions=decisions))

    def write(self, data):
        line = encoded(self.normalize(data))+b'\n'
        if self.bytes+len(line) > self.limit:
            raise RuntimeError('diagnostic trace exceeds 128 MiB uncompressed per match')
        self.stream.write(line)
        self.stream.flush()  # timeoutでもそれまでの記録を残す
        self.digest.update(line)
        self.bytes += len(line)
        self.frames += 1

    def reset(self, manager, match_info):
        started = time.perf_counter()
        if self.frames:
            raise RuntimeError('one fresh process per diagnostic match required')
        frame = self.snapshot(manager)
        assert len(frame['fighters']) == 10 and all(x['alive'] for x in frame['fighters'].values())
        config = self.normalize(dict(manager=manager.getManagerConfig()(),
            factory=manager.getFactoryModelConfig(True)(), match_info=match_info))
        # match_infoには結果ディレクトリが入る可能性があるので比較用hashには含めない。
        self.config_hash = hashlib.sha256(encoded({k:config[k] for k in ('manager','factory')})).hexdigest()
        self.initial_hash = hashlib.sha256(encoded(frame)).hexdigest()
        save(self.directory/'initial_config.json', config)
        save(self.directory/'track_ids.json', self.ids)
        self.write(dict(kind='reset', state=frame))
        self.seconds += time.perf_counter()-started

    def after_step(self, manager, actions, action_time):
        started = time.perf_counter()
        self.steps += 1
        self.write(dict(kind='step', index=self.steps, action_time=action_time,
                        actions=actions, state=self.snapshot(manager)))
        self.seconds += time.perf_counter()-started

    def close(self, completed):
        self.stream.close()
        save(self.directory/'coordinate_ids.json',self.normalizer.mapping())
        report = dict(completed=completed, frames=self.frames, steps=self.steps,
            uncompressed_bytes=self.bytes, trace_sha256=self.digest.hexdigest(),
            initial_state_sha256=self.initial_hash, config_sha256=self.config_hash,
            recording_seconds=self.seconds, canonicalization_version=2,
            canonicalization='sorted JSON; known track UUIDs mapped to asset names; CRS m/e UUIDs labeled by first occurrence, preserving identity relationships; no float rounding')
        save(self.directory/'trace_manifest.json', report)
        return report
