"""原本・全資料の確認台帳・Public集計を別の算術/データ走査で照合する。nativeなし。"""
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import unicodedata
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = dict(H4='h4_20261013_candidate', L50='learner50_20261014_candidate')
PINS = dict(
    H4='7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5',
    L50='e5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994')


def read(path):
    def reject(value):
        raise ValueError(value)
    return json.loads(path.read_bytes(), parse_constant=reject)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    checks = []
    manifest = read(HERE/'seminar/source_manifest.json')
    archive = Path(manifest['source_zip'])
    assert archive.stat().st_size == manifest['archive_bytes']
    assert sha(archive.read_bytes()) == manifest['archive_sha256']
    with zipfile.ZipFile(archive) as z:
        members = {}
        for info in z.infolist():
            name = info.filename
            # Finder ZIPにはUTF-8のファイル名でもUTF-8 flagがない場合がある。
            if not info.flag_bits & 0x800:
                name = name.encode('cp437').decode('utf-8')
            name = unicodedata.normalize('NFC', name)
            if not info.is_dir() and not name.startswith('__MACOSX/') and Path(name).name != '.DS_Store':
                assert name not in members
                members[name] = info.filename
        assert set(members) == {f['archive_member'] for f in manifest['files']}
        total_bytes = 0
        for f in manifest['files']:
            a = z.read(members[f['archive_member']])
            b = (HERE/f['path']).read_bytes()
            assert a == b and len(b) == f['bytes'] and sha(b) == f['sha256']
            total_bytes += len(b)
    assert Counter(Path(f['path']).suffix for f in manifest['files']) == {'.png': 24, '.mov': 7, '.md': 1}
    checks.append('archive content inventory and all 32 bytes/SHA match; metadata excluded')

    screen = read(HERE/'seminar/screenshots_review.json')
    images = {f['path']: f['sha256'] for f in manifest['files'] if f['path'].endswith('.png')}
    assert len(screen['files']) == 24
    assert {f['path']: f['sha256'] for f in screen['files']} == images
    assert {f['index'] for f in screen['files']} == set(range(1, 25))
    assert all(f['review'] == 'individual original-resolution visual inspection completed' for f in screen['files'])
    assert screen['memo_full_text_read']
    (HERE/screen['memo_path']).read_text(encoding='utf-8')
    video = read(HERE/'seminar/video_manifest.json')
    assert len(video) == 7
    assert {v['source'] for v in video} == {Path(f['path']).name for f in manifest['files'] if f['path'].endswith('.mov')}
    for v in video:
        assert v['audio_tracks'] == 0 and len(v['frames']) == 3
        assert all(0 <= f['actual_seconds'] <= v['duration_seconds'] for f in v['frames'])
        assert (HERE/'seminar/video_frames'/v['sheet']).read_bytes().startswith(b'\x89PNG')
    checks.append('24 manual image-review receipts cover every PNG; memo receipt and 7 x 3 video sample ranges verified')

    report = read(HERE/'public/summary.json')
    rows = list(csv.DictReader((HERE/'public/matches.csv').open(newline='')))
    assert len(rows) == report['detail_rows'] == 40
    raw_bytes = 0
    decisions = 0
    aircraft_rows = list(csv.DictReader((HERE/'public/h4_aircraft.csv').open(newline='')))
    match_rows = list(csv.DictReader((HERE/'public/h4_matches.csv').open(newline='')))
    assert len(aircraft_rows) == 80 and len(match_rows) == 20
    h4 = read(HERE/'public/h4_diagnosis.json')
    for batch, batch_data in report['batches'].items():
        for agent, a in batch_data['agents'].items():
            path = HERE/a['raw_path']
            raw = path.read_bytes()
            assert raw == Path(a['source_path']).read_bytes()
            assert len(raw) == a['bytes'] and sha(raw) == a['sha256']
            raw_bytes += len(raw)
            data = read(path)
            exact_head = json.loads(raw, parse_float=Decimal)[0]
            assert str(exact_head['score']) == a['public_score']
            previous = (ROOT/f'experiments/2026-10-16_public-batch-0600-recovery/recovered/{NAMES[agent]}.txt'
                        if batch == '1500' else HERE/f'public/1500/recovered/20261016_1500_{NAMES[agent]}.txt')
            old_head = json.loads(previous.read_bytes(), parse_float=Decimal)[0]
            assert exact_head['score'] - old_head['score'] == Decimal(a['public_delta'])
            assert a['header_record_delta'] == {k: exact_head['record'][k]-old_head['record'][k] for k in exact_head['record']}
            count = Counter(m['result'] for m in data[1:])
            assert all(count[k] == n for k, n in a['detail_results'].items())
            scores = [m['detail']['scores'][m['own']] for m in data[1:]]
            mean = math.fsum(scores)/len(scores)
            se = math.sqrt(math.fsum((s-mean)**2 for s in scores)/(len(scores)*(len(scores)-1)))
            assert math.isclose(mean, float(a['mean_score']), rel_tol=0, abs_tol=1e-15)
            assert math.isclose(se, float(a['se']), rel_tol=0, abs_tol=1e-15)
            assert sum(m['detail']['error'] for m in data[1:]) == a['errors'] == 0
            assert [m['detail']['numAlives'][m['own']] for m in data[1:] if m['result'] == 'Lose'] == list(map(float, a['loss_survivors']))
            for index, m in enumerate(data[1:], 1):
                row, = [r for r in rows if r['batch'] == batch and r['agent'] == agent and int(r['detail']) == index]
                d = m['detail']
                assert row['result'] == m['result'] and row['own'] == m['own']
                assert float(row['own_score']) == d['scores'][m['own']]
                assert float(row['own_num_alives']) == d['numAlives'][m['own']]
                assert row['endReason'] == d['endReason']
                if agent == 'L50':
                    assert d['logs'] == {}
                    continue
                series = {n: [] for n in range(1, 5)}
                logs = d['logs']
                for obs in logs['observations']:
                    for port, v in obs['data'].items():
                        series[int(v['own'][8])].append((obs['ptime'], v['own'][9]))
                        decisions += 1
                for number, s in series.items():
                    ar, = [r for r in aircraft_rows if r['batch'] == batch and int(r['match']) == index and int(r['aircraft']) == number]
                    assert int(ar['samples']) == len(s)
                    assert float(ar['last_time']) == s[-1][0]
                    assert float(ar['ammo_decrease']) == s[0][1]-s[-1][1]
                    assert (ar['disappeared'] == 'True') == (s[-1][0] != logs['observations'][-1]['ptime'])
                mr, = [r for r in match_rows if r['batch'] == batch and int(r['match']) == index]
                assert float(mr['own_survivors']) == d['numAlives'][m['own']]
                assert (mr['central_both_disappear'] == 'True') == all(series[n][-1][0] < logs['observations'][-1]['ptime'] for n in (2, 3))
    assert raw_bytes == 7_731_025
    assert decisions == sum(b['decisions'] for b in h4['batches']) == 14_509
    checks.append('4 Downloads copies; Decimal rating deltas; independent float/fsum SE; all 40 outcomes and CSV rows')
    checks.append('all 20 H4 matches / 80 aircraft / 14,509 target decisions: final survivors, ammo differences and disappearance receipts')

    hypotheses = read(HERE/'public/aggregation_hypotheses.json')
    for r in hypotheses['reports']:
        name = NAMES[r['agent']]
        batch = r['batch']
        path = (ROOT/f'experiments/2026-10-16_public-batch-0600-recovery/recovered/{name}.txt'
                if batch == '0600' else HERE/f'public/{batch}/recovered/20261016_{batch}_{name}.txt')
        data = json.loads(path.read_bytes(), parse_float=Decimal)[1:]
        if r['skipped_for_invalid_detail']:
            assert any(m['detail']['error'] for m in data)
            continue
        blue = [m['detail']['scores']['Blue'] for m in data if m['own'] == 'Blue']
        red = [m['detail']['scores']['Red'] for m in data if m['own'] == 'Red']
        compatible = 0
        for order in itertools.permutations(range(5)):
            sums = [red[i]+blue[order[i]] for i in range(5)]
            actual = dict(win=sum(s > 1 for s in sums), loss=sum(s < 1 for s in sums), draw=sum(s == 1 for s in sums), nocontest=0)
            compatible += actual == r['header_increment']
        assert compatible == r['compatible_pairings']
    checks.append('all 120 candidate color pairings independently re-counted; compatibility is not server specification')

    code = read(HERE/'code_audit.json')
    for agent, pin in PINS.items():
        assert sha((ROOT/f'submissions/{NAMES[agent]}.zip').read_bytes()) == pin
    with zipfile.ZipFile(ROOT/code['l50_zip']['path']) as z:
        for member in code['l50_zip']['members']:
            assert sha(z.read(member['path'])) == member['sha256']
            assert z.getinfo(member['path']).file_size == member['bytes']
    for f in code['source_files']:
        assert sha((ROOT/f['path']).read_bytes()) == f['sha256']
    checks.append('both submitted ZIP pins unchanged; all 13 L50 member hashes and cited local source hashes')

    for path in HERE.rglob('*.md'):
        if 'raw' in path.parts:
            continue
        for label, target in re.findall(r'\[([^\]]+)\]\(([^)]+)\)', path.read_text()):
            if not target.startswith(('https://', 'http://', '#')):
                destination = path.parent/target.split('#')[0]
                if destination.resolve() != HERE/'audit.json':  # この実行の最後に生成する。
                    assert destination.exists(), (path, label, target)
    for path in (HERE/'public').glob('*.csv'):
        assert b'\r\n' not in path.read_bytes()
    checks.append('new report local links exist and CSV uses LF')

    result = dict(status='passed',checks=checks, seminar_content_files=32, screenshot_manual_receipts=24,
        video_sampled_files=7,video_sampled_frames=21,full_video_review=False,archive_content_bytes=total_bytes,
        public_raw_files=4, public_raw_bytes=raw_bytes,public_detail_rows=40,h4_decisions=decisions,
        zip_pins=PINS,controlled_performance_samples_added=0,native_runs=0,model_loads=0,external_api_calls=0)
    (HERE/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__ == '__main__':
    main()
