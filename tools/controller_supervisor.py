"""controller の見張り（2026-12-06 追加）。次の3つだけを行う。どれも凍結したコード・seed・条件は変えない。

1. 一覧の失敗で止まった controller の再開（--restart）
   Kaggle の一覧API（POST前の空き枠の確認）は、一覧を取る controller が重なると 429（Too Many Requests）を返す（12/06 08:17 JST に確認）。
   E2 の launch.py は一覧の失敗のやり直しを持たないので1回で止まり、EVF・PD・RC の launch.py も20回続くと止まる。
   止まった controller は、起動済みの job を全回収・検査してから終わる（POST済みの job は失わない）。手順書の「止まっていたら同じコマンドで再開」を、
   次の条件が全部そろったときだけ自動で行う。どれか1つでも合わなければ再開せず、1行出して終わる（モデルを起こす）。
   - controller が動いていない（control.py の lock を取れる）。all_cases_completion.json が無い。clock.json の期限の前。
   - live/post_error.json：通信の失敗（HTTPError など）で、呼び出しの並びが control.main → launch.post → platform_api.live_slots → platform_api.listing、
     listing より先は transport.py と標準ライブラリ（urllib・http・socket・ssl・json）だけ（POST前・attempt dir を作る前の一覧の失敗。保存の失敗〈ディスク〉などは含めない）。
     （12/08 から E2C・EVFC は live_slots → slot_gate.shared_kernel_listing → listing。間の slot_gate の1段だけを除いて同じ判定にする）
     12/09 から、一覧の後の状態の確認の失敗（live_slots 自身が ConnectionError、呼び出しの並びが control.main → launch.post → live_slots だけ）も同じに扱う。
   - live/error.json：drain の後の停止（control.py の RuntimeError）。live/state.json：pending が空、failed_jobs が空。
   - post_error.json の時刻から --backoff 秒（既定180秒）が過ぎた。同じ実行dirの自動再開が直近1時間に --max-per-hour 回（既定6回）未満。
   再開の前に live/incident_<UTC>_listing_error_auto/ へ controller.out の写し・error.json・post_error.json・state.json・listing_retry.json と README.json を残す。
   その実行dirで python3 -B control.py を起動する（POST済みは再POSTしない）。
   1b. 空き枠を見つけて attempt dir を作った後、POST前の入力の確認（launch.post → platform_api.listing／transport.get／platform_api.input_status）が
   通信の失敗で止まった場合（12/06 08:37 JST に E2 で確認）：その attempt dir に job01/post_once.lock（POSTの直前に書く）・execution.json・request.json・post.json が無く、
   git に凍結の commit も無いことを確かめてから、その dir を記録へ unposted_attempt_<名前> として移し、同じ serial で作り直せるようにして再開する（POSTしていないので再試行の枠は使わない）。
2. 後から起動する controller（--deferred DIR=AFTER1,AFTER2）
   指定の実行dir（AFTER）がどれも、未起動の job を持たなくなった（plan.json の全 job に attempt がある）か完了したら、DIR の controller を起動する。
   一覧を取る controller を同時に2つまでにして 429 を減らすため（RC は 08:00 JST に起動し、08:21 に止めた。POST 0）。起動の後は 1. の対象になる。
3. 一覧の写しの圧縮（--compact、30分ごと）：tools/compact_prepost.py（15分より前の写しを tar.xz にまとめ、全ファイルを照合してから元を消す）。
使い方：python3 -B tools/controller_supervisor.py --restart DIR ... --deferred DIR=AFTER,... --compact DIR ...（DIR は experiments/ からの名前）
"""
import argparse
import fcntl
import json
import re
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / 'experiments'
sys.path.insert(0, str(ROOT / 'tools'))
import compact_prepost

NETWORK_ERRORS = {'HTTPError', 'URLError', 'TimeoutError', 'timeout', 'ConnectionResetError', 'ConnectionAbortedError', 'ConnectionRefusedError',
                  'ConnectionError', 'RemoteDisconnected', 'IncompleteRead', 'SSLError', 'SSLEOFError', 'SSLZeroReturnError', 'JSONDecodeError',
                  'ValueError', 'BrokenPipeError'}
AFTER_LISTING_FILES = {'transport.py', 'request.py', 'client.py', 'socket.py', 'ssl.py', 'decoder.py', '__init__.py'}
PYTHON = shutil.which('python3')


def now():
    return datetime.now(timezone.utc)


def log(*parts):
    print(now().astimezone().strftime('%m/%d %H:%M:%S'), *parts, flush=True)


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    tmp = path.with_name(path.name + '.saving')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')
    tmp.replace(path)


def lock_name(d):
    names = sorted(set(re.findall(r"with \(HERE/'(controller[a-z0-9_]*\.lock)'\)\.open\('a'\) as lock:", (d / 'control.py').read_text())))
    if len(names) != 1:
        raise RuntimeError('cannot tell the controller lock of %s: %r' % (d.name, names))
    return names[0]


def running(d):
    with (d / lock_name(d)).open('a') as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(f, fcntl.LOCK_UN)
        return False


def complete(d):
    return (d / 'all_cases_completion.json').exists()


def expired(d):
    return now() >= datetime.fromisoformat(read(d / 'clock.json')['deadline_utc'])


def unlaunched(d):
    jobs = {j['id'] for j in read(d / 'plan.json')['jobs']}
    launched = {read(p)['id'] for p in (d / 'runs').glob('*/job.json')}
    return jobs - launched


def unposted(d):
    """runs/ の下の、POSTの直前に書く job01/post_once.lock が無い attempt dir。"""
    return sorted(p for p in (d / 'runs').glob('*') if p.is_dir() and not (p / 'job01/post_once.lock').exists())


def never_posted(attempt):
    """attempt dir が POST の手前（凍結の commit の前）で止まったか。POST・commit の印が1つでもあれば False。"""
    folder = attempt / 'job01'
    if any((folder / n).exists() for n in ('post_once.lock', 'execution.json', 'request.json', 'post.json', 'response.json', 'acceptance.json', 'post_exception.json')):
        return False
    if not (attempt / 'job.json').exists():
        return False
    r = subprocess.run(['git', 'log', '--format=%h', '--', str(attempt.relative_to(ROOT))], cwd=ROOT, capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == ''


DISK_RESUME_BYTES = int(12.25 * 1024 ** 3)   # 空き容量の確認で止まった controller は、空きがこれ以上に戻ってから再開する


def disk_check_line(d):
    """launch.py の起動前の空き容量の確認（12GiB の assert）の行番号。無ければ None。"""
    try:
        lines = (d / 'launch.py').read_text().splitlines()
    except OSError:
        return None
    hits = [i + 1 for i, line in enumerate(lines) if line.strip() == 'assert shutil.disk_usage(HERE).free>=12*1024**3']
    return hits[0] if len(hits) == 1 else None


def benign(d):
    """止まった controller が「POST前の通信の失敗だけで止まった」か。戻り値 (True, (post_error, 退避する attempt dir か None)) か (False, 理由)。"""
    pe, er, st = d / 'live/post_error.json', d / 'live/error.json', d / 'live/state.json'
    if not (pe.exists() and er.exists() and st.exists()):
        return False, 'stopped without live/post_error.json, error.json and state.json'
    post, err, state = read(pe), read(er), read(st)
    disk_stop = post.get('error_type') == 'AssertionError' and disk_check_line(d) is not None and [
        (f.get('file'), f.get('function'), f.get('line')) for f in post.get('frames', [])] == [
        ('control.py', 'main', post['frames'][0].get('line')), ('launch.py', 'post', disk_check_line(d))]
    if post.get('error_type') not in NETWORK_ERRORS and not disk_stop:
        return False, 'post error %r is not a network error' % post.get('error_type')
    if err.get('error_type') != 'RuntimeError' or [(f.get('file'), f.get('function')) for f in err.get('frames', [])] != [('control.py', '<module>'), ('control.py', 'main')]:
        return False, 'error.json is not the drain-then-stop RuntimeError'
    if state.get('status') != 'draining_review_required' or state.get('pending') or state.get('failed_jobs'):
        return False, 'state.json has pending or failed jobs: %r' % {k: state.get(k) for k in ('status', 'pending', 'failed_jobs')}
    if disk_stop:
        # 12/09：起動前の空き容量の確認（12GiB、launch.post の assert、attempt dir を作る前）で止まった。POSTの前。
        if unposted(d):
            return False, 'disk-check stop with an attempt dir without post_once.lock: %r' % [p.name for p in unposted(d)]
        return True, (post, None)
    frames = [(f.get('file'), f.get('function')) for f in post.get('frames', [])]
    if frames[2:4] == [('platform_api.py', 'live_slots'), ('slot_gate.py', 'shared_kernel_listing')]:
        frames = frames[:3] + frames[4:]   # 12/08：E2C・EVFC は一覧を slot_gate の共有の写し経由で取る。間の1段を除いて同じ判定（slot_gate の中の失敗は listing に届かないので当たらない）
    loose = unposted(d)
    if frames[:4] == [('control.py', 'main'), ('launch.py', 'post'), ('platform_api.py', 'live_slots'), ('platform_api.py', 'listing')]:
        # 1. 空き枠の確認の一覧（attempt dir を作る前）
        if any(f not in AFTER_LISTING_FILES for f, _ in frames[4:]):
            return False, 'post error went past the listing into %r' % [f for f, _ in frames[4:] if f not in AFTER_LISTING_FILES]
        if loose:
            return False, 'an attempt dir without post_once.lock exists after a slot-listing failure: %r' % [p.name for p in loose]
        return True, (post, None)
    if frames == [('control.py', 'main'), ('launch.py', 'post'), ('platform_api.py', 'live_slots')] and post.get('error_type') == 'ConnectionError':
        # 1c. 12/09（HG で確認）：一覧の後、実行中に見える行の状態の確認（kernels/status）が429などで通らず、live_slots 自身が ConnectionError を出した。
        # attempt dir を作る前で、POSTの前。1. と同じ扱い。
        if loose:
            return False, 'an attempt dir without post_once.lock exists after a live-status failure: %r' % [p.name for p in loose]
        return True, (post, None)
    if frames[:2] == [('control.py', 'main'), ('launch.py', 'post')] and len(frames) >= 3 and frames[2] in (
            ('platform_api.py', 'listing'), ('transport.py', 'get'), ('platform_api.py', 'input_status')):
        # 1b. attempt dir を作った後、POST前の入力の確認（データセット・kernel の入力）
        if any(f not in AFTER_LISTING_FILES | {'platform_api.py'} for f, _ in frames[3:]):
            return False, 'post error went past the input checks into %r' % [f for f, _ in frames[3:] if f not in AFTER_LISTING_FILES | {'platform_api.py'}]
        if len(loose) != 1 or not never_posted(loose[0]):
            return False, 'input-check failure without exactly one never-posted attempt dir: %r' % [p.name for p in loose]
        return True, (post, loose[0])
    return False, 'post error frames are not a pre-POST network failure: %r' % frames[:5]


def start(d, record_dir, record):
    out = (d / 'controller.out').open('ab')
    proc = subprocess.Popen([PYTHON, '-B', 'control.py'], cwd=d, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    out.close()
    for _ in range(30):
        time.sleep(1)
        if proc.poll() is not None or running(d):
            break
    record.update(started_pid=proc.pid, started_at=now().isoformat(), python=PYTHON, alive_after_start=proc.poll() is None)
    save(record_dir / 'README.json', record)
    return proc


def restart(d, info, history):
    post, attempt = info
    state = read(d / 'live/state.json')
    at = datetime.fromisoformat(post['at'])
    disk = post.get('error_type') == 'AssertionError'
    base = d / 'live' / ('incident_%s_%s_auto' % (at.strftime('%Y%m%dT%H%M%SZ'), 'disk_check' if disk else 'listing_error'))
    record_dir, k = base, 1
    while record_dir.exists():
        k += 1
        record_dir = Path('%s_%d' % (base, k))
    record_dir.mkdir()
    if (d / 'controller.out').exists():
        shutil.copy2(d / 'controller.out', record_dir / 'controller_out_before_restart.txt')
    for n in ('error.json', 'post_error.json'):
        shutil.move(str(d / 'live' / n), str(record_dir / n))
    for n in ('state.json', 'listing_retry.json'):
        if (d / 'live' / n).exists():
            shutil.copy2(d / 'live' / n, record_dir / n)
    moved = None
    if attempt is not None:
        moved = 'unposted_attempt_' + attempt.name
        shutil.move(str(attempt), str(record_dir / moved))
    record = dict(status='controller_auto_restarted_after_disk_check' if disk else 'controller_auto_restarted_after_listing_error', supervisor='tools/controller_supervisor.py', moved_unposted_attempt=moved,
                  cause=('the free-disk check before POST (launch.post asserts at least 12 GiB free, before any attempt dir); resumed after free space was back at %.2f GiB or more' % (DISK_RESUME_BYTES / 1024 ** 3) if disk else
                         'the owner kernel listing before POST (launch.post -> live_slots -> listing, before any attempt dir)' if attempt is None else
                         'a pre-POST input check (launch.post -> %s) after the attempt dir %s was prepared (no post_once.lock, no freeze commit, never posted)'
                         % (post['frames'][2].get('function'), attempt.name))
                        + ' raised %s at %s; the controller stopped new launches, recovered and verified every started job, and exited' % (post['error_type'], post['at']),
                  posts_made_by_the_failed_call=0, accepted_at_stop=state.get('accepted'), pending_at_stop=state.get('pending'),
                  failed_jobs=state.get('failed_jobs'), retries_used=state.get('retries_used'),
                  unchanged='code, seeds, cards, judge, retry budget and limits are unchanged; the same command (python3 -B control.py) is restarted')
    proc = start(d, record_dir, record)
    history.setdefault(d.name, []).append(time.time())
    log('restarted', d.name, 'pid', proc.pid, 'after', post['error_type'], post['at'][11:19], 'record', record_dir.name, 'moved', moved)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--restart', nargs='*', default=[])
    ap.add_argument('--deferred', nargs='*', default=[])
    ap.add_argument('--compact', nargs='*', default=[])
    ap.add_argument('--backoff', type=float, default=180.0)
    ap.add_argument('--max-per-hour', type=int, default=6)
    ap.add_argument('--compact-every', type=float, default=1800.0)
    ap.add_argument('--interval', type=float, default=60.0)
    args = ap.parse_args()
    supervised = [EXP / n for n in args.restart]
    deferred = {}
    for spec in args.deferred:
        name, after = spec.split('=')
        deferred[EXP / name] = [EXP / a for a in after.split(',')]
    compact_dirs = [EXP / n for n in args.compact]
    for d in supervised + list(deferred) + [a for v in deferred.values() for a in v] + compact_dirs:
        assert (d / 'control.py').exists() or (d / 'live').exists(), d
    for d in supervised + list(deferred):
        lock_name(d)
    log('supervising restart=%s deferred=%s compact=%s backoff=%ss max/h=%d' % (
        [d.name for d in supervised], {d.name: [a.name for a in v] for d, v in deferred.items()}, [d.name for d in compact_dirs], args.backoff, args.max_per_hour))
    history = {}
    last_compact = 0.0
    while True:
        # 2. 後から起動する controller
        for d, after in list(deferred.items()):
            if complete(d):
                del deferred[d]
                continue
            if running(d):
                del deferred[d]
                supervised.append(d)
                log('deferred', d.name, 'is already running; supervising it')
                continue
            if any((d / 'live' / n).exists() for n in ('error.json', 'post_error.json')):
                log('STOP deferred', d.name, 'has error files; needs review')
                return 2
            if expired(d):
                log('STOP deferred', d.name, 'deadline passed before its start')
                return 2
            if all(complete(a) or not unlaunched(a) for a in after):
                record_dir = d / 'live' / ('start_%s_deferred' % now().strftime('%Y%m%dT%H%M%SZ'))
                record_dir.mkdir(parents=True)
                proc = start(d, record_dir, dict(status='deferred_controller_started', supervisor='tools/controller_supervisor.py',
                                                 reason='every one of %s has launched all its jobs or completed; at most two controllers list the owner kernels at a time'
                                                        % [a.name for a in after]))
                del deferred[d]
                supervised.append(d)
                log('started deferred', d.name, 'pid', proc.pid)
        # 1. 一覧の失敗で止まった controller の再開
        for d in list(supervised):
            if complete(d):
                supervised.remove(d)
                log('complete', d.name)
                continue
            if running(d):
                continue
            ok, info = benign(d)
            if not ok:
                log('STOP', d.name, 'stopped for a reason this supervisor does not handle:', info)
                return 2
            if expired(d):
                log('STOP', d.name, 'deadline passed')
                return 2
            age = (now() - datetime.fromisoformat(info[0]['at'])).total_seconds()
            if age < args.backoff:
                continue
            if info[0].get('error_type') == 'AssertionError' and shutil.disk_usage(ROOT).free < DISK_RESUME_BYTES:
                continue   # 空き容量が戻るまで待つ（再開の回数には数えない）
            recent = [t for t in history.get(d.name, []) if time.time() - t < 3600]
            if len(recent) >= args.max_per_hour:
                log('STOP', d.name, 'restarted %d times in the last hour; needs review' % len(recent))
                return 2
            restart(d, info, history)
        # 3. 一覧の写しの圧縮
        if compact_dirs and time.time() - last_compact >= args.compact_every:
            last_compact = time.time()
            before = shutil.disk_usage(ROOT).free
            for d in compact_dirs:
                try:
                    rec = compact_prepost.compact(d, 15.0)
                    if rec.get('status') == 'compacted_and_verified':
                        log('compacted', d.name, rec['snapshot_dirs'], 'snapshots', rec['original_bytes'], '->', rec['archive_bytes'], 'bytes')
                except BaseException:
                    log('compaction failed for', d.name, traceback.format_exc().splitlines()[-1])
            log('free %.3f -> %.3f GiB' % (before / 1024 ** 3, shutil.disk_usage(ROOT).free / 1024 ** 3))
        if not supervised and not deferred and not compact_dirs:
            log('nothing left to supervise')
            return 0
        time.sleep(args.interval)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        log('STOP supervisor error', traceback.format_exc().splitlines()[-1])
        traceback.print_exc()
        sys.exit(3)
