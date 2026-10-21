"""対戦側だけの真値。NativeHooks/shadowへ参照も対応表も渡さない。"""
from evidence import native, save
from trace_io import Recorder
import time


class Truth:
    def __init__(self, dest, budget):
        from ASRCAISim1.core import Fighter, Missile, Entity
        self.recorder = Recorder(dest, Fighter, Missile)
        self.Entity = Entity
        self.Fighter = Fighter
        self.event_seconds = 0.
        self.profile_event_intervals=[]
        from evidence import Stream
        self.events = Stream(dest/'truth_events.jsonl.gz', budget)
        self.dest = dest

    def reset(self, manager, match_info):
        self.recorder.reset(manager, match_info)
        self.manager = manager
        accessor = manager.getRuler()().manager
        def shot(args):
            started = time.perf_counter()
            actor = self.Entity.from_json(args[0])
            # 配布ソースではShotの発行元はWeaponController。親Fighterを取得する。
            fighter = actor if isinstance(actor, self.Fighter) else actor.parent()
            assert isinstance(fighter, self.Fighter)
            missile = fighter.missiles[fighter.nextMsl-1]()
            self.events.write(dict(kind='Shot', time=float(manager.getElapsedTime()), team=fighter.getTeam(),
                shooter=fighter.getFullName(), missile=missile.getFullName(), target=str(fighter.target.truth)))
            ended=time.perf_counter();self.event_seconds+=ended-started
            self.profile_event_intervals.append(dict(kind='Shot',start=started,end=ended))
        def hit(args):
            started = time.perf_counter()
            weapon = self.Entity.from_json(args['wpn']); target = self.Entity.from_json(args['tgt'])
            self.events.write(dict(kind='Hit', time=float(manager.getElapsedTime()), team=weapon.getTeam(),
                missile=weapon.getFullName(), target=target.getFullName()))
            ended=time.perf_counter();self.event_seconds+=ended-started
            self.profile_event_intervals.append(dict(kind='Hit',start=started,end=ended))
        def crash(args):
            started = time.perf_counter()
            asset = self.Entity.from_json(args)
            self.events.write(dict(kind='Crash', time=float(manager.getElapsedTime()), asset=asset.getFullName()))
            ended=time.perf_counter();self.event_seconds+=ended-started
            self.profile_event_intervals.append(dict(kind='Crash',start=started,end=ended))
        accessor.addEventHandler('Shot', shot); accessor.addEventHandler('Hit', hit); accessor.addEventHandler('Crash', crash)
        # 真の役割は初期弾数から対戦側で固定。以後弾数0になった戦闘機を護衛と誤認しない。
        initial = self.recorder.snapshot(manager)
        self.roles = {n: ('escort' if f['remaining_missiles'] == 0 else 'fighter') for n, f in initial['fighters'].items()}
        assert sum(v == 'escort' for v in self.roles.values()) == 2
        save(self.dest/'truth_roles.json', self.roles)

    def step(self, manager, actions, when):
        self.recorder.after_step(manager, native(actions), when)

    def close(self, completed):
        report = self.recorder.close(completed)
        # 後から生成された誘導弾も含め、最後の対応表を保存する。
        save(self.dest/'track_ids_final.json', self.recorder.ids)
        report['events'] = self.events.close()
        save(self.dest/'truth_manifest.json', report)
