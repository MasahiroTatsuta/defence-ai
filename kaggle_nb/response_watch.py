"""保存版の新しいログが300秒途絶えたら再アップロード要求を一度保存する。

stdlibのみ。API pollingの成功ではタイマーを戻さない。POSTはCodexが許可済みの
同条件ランチャーで行う。旧版のwatch.py/SSE/回収処理とは独立して動く。
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time

TERMINAL = {'complete', 'error', 'cancelAcknowledged'}
THRESHOLD = 300


def parse(value):
    result = datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('timezone required')
    return result


def assess(started, live, remote_status, now):
    if remote_status in TERMINAL:
        return dict(status='terminal', remote_status=remote_status)
    last = parse(started)
    if live.get('event_count', 0) > 0 and live.get('last_event_utc'):
        last = max(last, parse(live['last_event_utc']))
    silent = (now - last).total_seconds()
    if silent < 0:
        raise ValueError('response timestamp is in the future')
    return dict(status='retry_required' if silent >= THRESHOLD else 'responsive',
                remote_status=remote_status, silence_seconds=silent,
                threshold_seconds=THRESHOLD, last_response_utc=last.isoformat())


def write(path, value):
    temp = path.with_suffix('.saving')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temp.replace(path)


def check(experiment):
    folder = Path(experiment).resolve()
    start = (folder / 'job01/post_once.lock').read_text()
    paths = [folder / 'watch_state.json', folder / 'live/state.json']
    originals = {str(p.relative_to(folder)): p.read_bytes() for p in paths if p.exists()}
    watch = json.loads(originals.get('watch_state.json', b'{}'))
    live = json.loads(originals.get('live/state.json', b'{}'))
    result = assess(start, live, watch.get('remote_status'), datetime.now(timezone.utc))
    result.update(checked_utc=datetime.now(timezone.utc).isoformat(), pid=os.getpid(),
                  experiment=str(folder), posts_performed=0)
    out = folder / 'response_watch'
    out.mkdir(exist_ok=True)
    if result['status'] == 'retry_required':
        request = out / 'retry_request.json'
        try:
            with request.open('x') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
                f.write('\n')
        except FileExistsError:
            pass
        else:
            # 検出時点の読み取ったbytesを保存し、稼働中ファイルを凍結原本と混同しない。
            for name in ('job01/post_once.lock', 'job01/execution.json', 'job01/latest-status.json'):
                path = folder / name
                if path.exists():
                    originals[name] = path.read_bytes()
            receipt = {}
            for name, data in originals.items():
                target = out / 'snapshot' / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                receipt[name] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            write(out / 'snapshot_inventory.json', receipt)
    write(out / 'state.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment', type=Path, required=True)
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    previous = None
    while True:
        result = check(args.experiment)
        if result['status'] != previous:
            print(json.dumps(result, ensure_ascii=False), flush=True)
            previous = result['status']
        if not args.watch or result['status'] in ('terminal', 'retry_required'):
            return
        time.sleep(30)


if __name__ == '__main__':
    main()
