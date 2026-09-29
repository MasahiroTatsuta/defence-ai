"""比較Bの設定だけを作成。更新目標と時間上限以外の学習設定は維持。"""
import json
from pathlib import Path
import sys
import yaml
from prepare_pair import main as prepare_pair

def main(out):
    prepare_pair(out,Path.cwd())
    # Aの学習は実行しない。生成設定を比較原本として残す。
    p=out/'B_h4/training_config.yaml';config=yaml.safe_load(p.read_text())
    config['train_args']['Learner'].update(time_limit=14400,diagnostic_max_updates=20000)
    p.write_text(yaml.safe_dump(config,sort_keys=False))
    (out/'diagnostic_plan.json').write_text(json.dumps(dict(mode='diagnosis_only',initial='fixed_Learner-50',
        target_updates=20000,training_time_limit=14400,full_resume=False,checkpoint_before_changes='6c03b90'),indent=2))

if __name__=='__main__':main(Path(sys.argv[1]).resolve())
