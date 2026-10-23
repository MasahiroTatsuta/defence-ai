"""対戦側のShot→環境step対応。判断側へ参照を渡さない。"""
from evidence import Stream, save, read
from truth import Truth


class MissionTruth(Truth):
    def __init__(self, dest, budget):
        super().__init__(dest, budget)
        self.action_time = None
        self.links = Stream(dest / 'shot_links.jsonl.gz', budget)
        original = self.events
        owner = self

        class Events:
            @property
            def seconds(self):
                return original.seconds + owner.links.seconds

            def write(self, row):
                original.write(row)
                if row['kind'] == 'Shot':
                    if owner.action_time is None or row['time'] < owner.action_time:
                        raise ValueError('Shot outside observed environment step')
                    owner.links.write(dict(row, action_time=owner.action_time))

            def close(self):
                return original.close()
        self.events = Events()

    def begin_step(self, action_time):
        if self.action_time is not None and action_time <= self.action_time:
            raise ValueError('non-monotonic environment steps')
        self.action_time = action_time

    def close(self, completed):
        # 基底Truth.closeはmanifestへ保存し、戻り値を返さない。
        super().close(completed)
        report = read(self.dest / 'truth_manifest.json')
        report['shot_links'] = self.links.close()
        save(self.dest / 'truth_manifest.json', report)
        return report
