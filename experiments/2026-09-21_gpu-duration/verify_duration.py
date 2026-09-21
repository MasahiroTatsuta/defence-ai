"""正常な6時間終了・実更新・保存重みを照合する。"""
import json
from pathlib import Path
import re
import sys

def check_duration(log, report):
    elapsed = [float(x) for x in re.findall(r'elapsedTime ([0-9.]+) sec\.', log)]
    if 'Time limit reached.' not in log or not elapsed or max(elapsed) < 21600:
        raise ValueError('6時間の学習完了を確認できません。途中保存重みは残っています。')
    if report['epoch'] < 3 or report['generated_matches'] <= 14:
        raise ValueError('疎通時より多い学習エポック・試合生成を確認できません。')
    return dict(report, target_epochs=None, reached_target=True,
                training_elapsed_seconds=max(elapsed), target_training_seconds=21600,
                note='6時間学習の終了・有限重み確認。CPU対戦性能は未評価。')

def main():
    from verify_checkpoint import verify
    out = Path(sys.argv[1]).resolve()
    try:
        report = check_duration((out/'training.log').read_text(), verify(out))
    except Exception as exc:
        (out/'checkpoint_check.json').write_text(json.dumps(dict(status='failed', reason=str(exc)), ensure_ascii=False, indent=2))
        raise
    (out/'checkpoint_check.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
