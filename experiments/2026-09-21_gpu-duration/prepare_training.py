"""実行済み疎通設定から学習時間だけを延長する。"""
import json
from pathlib import Path
import sys
import yaml
from smoke_config import make_config

def prepare(out, sample):
    base = yaml.safe_load((sample/'R8_contest_open_sample_S_phase2.yaml').read_text())
    config = make_config(base, out/'training')
    config['train_args']['Learner'].update(epochs=-1, time_limit=6*3600)
    (out/'training_config.yaml').write_text(yaml.safe_dump(config, sort_keys=False))
    (out/'experiment.json').write_text(json.dumps(dict(
        experiment='six_hour_duration', starts_from='fresh initialization; seed 0',
        changes_from_smoke={'epochs':-1,'time_limit':21600},
        training_target_seconds=21600, training_watchdog_seconds=25200,
        notebook_budget_seconds=28800, checkpoint_interval_epochs=1,
        note='学習時間延長の試験。バッチ4・更新周期4を維持。性能は次のCPU評価で確認する。'),
        ensure_ascii=False, indent=2))
    return config

if __name__ == '__main__':
    prepare(Path(sys.argv[1]).resolve(), Path.cwd())
