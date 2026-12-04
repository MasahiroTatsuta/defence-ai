"""公開パッチ原票（experiments/*public*/recovered/*.txt）の読み込み（新しい対戦0、通信0、手元の記録だけ）。

- 系列：同じ提出の連続した原票。ファイル名から提出の名前（例 s1a、q1、r0_v120_20261112）を決め、record の合計が減ったら別の投稿（再投稿）として分ける。
- 掲載明細：原票の2件目以降。全原票で重複を除く（JSONの完全一致）。最初に現れた原票の提出・保存時刻を付ける。
- 相手の行動間隔（1秒／3秒）：12/01の診断（2026-12-01_public-opponent-diagnostic/public_opponents.py）の関数をそのまま使う。
出力：このdirの public_series.json（系列）と public_games.json（掲載明細の1試合1行の小さい表）。
全項目の public_details.json は大きいので、環境変数 CALIB_SCRATCH があるときだけそのdirへ書く（Git対象外の作業場所）。"""
import glob, json, os, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'experiments/2026-12-01_public-opponent-diagnostic'))
from public_opponents import seconds_per_step  # noqa: E402

# 提出の名前（候補）への対応。v1.2.0期の規則の段は CANDIDATES の名前にそろえる。
CANDIDATES = ['r0', 's1a', 'p1', 'w1', 'd2', 'w2', 'q1', 'l2', 'e1', 's3', 'g2h']


def submission_of(fname):
    """ファイル名 → (候補名, 投稿の名前)。投稿の名前は同じZIPの別投稿を分ける前の名前。"""
    b = os.path.basename(fname)[:-4]
    b = re.sub(r'^\d{8}_\d{4}_', '', b)          # 2026-10-17_public-batch-0900 の接頭辞
    b = re.sub(r'_\d+$', '', b)                     # 末尾の回収番号 _1, _2 ...
    b = b.rstrip('.')
    if 'rcap' in b:
        return 'rcap', 'rcap1p0_e30_20261023'
    m = re.match(r'learnerr0_(e30|v120)_(\d{8})', b)
    if m and not re.match(r'learnerr0_v120_\d{8}_ready$', b) and 'experimental' in b:
        pass
    m2 = re.match(r'learnerr0_([a-z0-9]+)_v120_\d{8}_experimental', b)
    if m2:
        return m2.group(1), m2.group(1)
    m3 = re.match(r'learnerr0_(e30|v120)_(\d{8})', b)
    if m3:
        return 'r0', f'r0_{m3.group(1)}_{m3.group(2)}'
    if b in ('s1a', 'p1', 'w1', 'd2', 'w2', 'q1', 'l2', 'e1', 's3', 'g2h'):
        return b, b
    return b, b                                      # h4_20261013_candidate, learner50_..., learnera25, a25, b26, learnerr1_e22 ...


def normalize_old(name):
    """10月の名前のゆれ（learnera25/a25 等）をそろえる。"""
    return {'learnera25': 'a25', 'learnerb26': 'b26'}.get(name, name)


def load():
    files = []
    for p in sorted(glob.glob(str(ROOT / 'experiments/*public*/recovered/*.txt'))):
        j = json.load(open(p))
        if not isinstance(j, list) or not j or 'score' not in j[0]:
            continue
        cand, post = submission_of(p)
        cand, post = normalize_old(cand), normalize_old(post)
        r = j[0].get('record', {})
        files.append(dict(path=os.path.relpath(p, ROOT), mtime=os.stat(p).st_mtime, cand=cand, post=post,
                          rating=j[0]['score'], win=r.get('win', 0), loss=r.get('loss', 0), draw=r.get('draw', 0),
                          nocontest=r.get('nocontest', 0), details=j[1:]))
    files.sort(key=lambda f: (f['post'], f['mtime']))
    # 系列：同じ投稿の名前で、record の合計が減ったら新しい投稿
    series = []
    for f in files:
        n = f['win'] + f['loss'] + f['draw']
        last = series[-1] if series else None
        if last and last['post'] == f['post'] and n >= last['points'][-1]['n']:
            last['points'].append(dict(time=f['mtime'], n=n, **{k: f[k] for k in ('rating', 'win', 'loss', 'draw', 'nocontest', 'path')}))
        else:
            sid = f"{f['post']}#{sum(s['post'] == f['post'] for s in series) + 1}"
            series.append(dict(id=sid, cand=f['cand'], post=f['post'],
                               points=[dict(time=f['mtime'], n=n, **{k: f[k] for k in ('rating', 'win', 'loss', 'draw', 'nocontest', 'path')})]))
    # 同じ原票が2つのdirに複製されている場合（同じ時刻・同じrecord）を除く
    for s in series:
        pts, seen = [], set()
        for p in s['points']:
            key = (p['n'], round(p['rating'], 6), p['win'], p['loss'], p['draw'])
            if key in seen:
                continue
            seen.add(key); pts.append(p)
        s['points'] = pts
    # 掲載明細（重複を除く）
    details, first = [], {}
    for f in sorted(files, key=lambda f: f['mtime']):
        for d in f['details']:
            k = json.dumps(d, sort_keys=True)
            if k in first:
                first[k]['seen_in'].append(f['path'])
                continue
            u = seconds_per_step(d['detail']) if d['detail'].get('numAlives') else None
            opp = 'Red' if d['own'] == 'Blue' else 'Blue'
            na = d['detail'].get('numAlives') or {}
            rec = dict(cand=f['cand'], post=f['post'], first_path=f['path'], first_time=f['mtime'], own=d['own'], result=d['result'],
                       step=d['detail']['step_count'], end=d['detail']['endReason'], unit=u,
                       seconds=(d['detail']['step_count'] * u if u else None),
                       score=d['detail']['scores'].get(d['own']), alive_own=na.get(d['own']), alive_opp=na.get(opp),
                       error=bool(d['detail']['error']), wall=d['detail']['finishedTime'], seen_in=[f['path']])
            first[k] = rec; details.append(rec)
    return files, series, details


def main():
    files, series, details = load()
    out_s = [dict(id=s['id'], cand=s['cand'], post=s['post'],
                  points=[{k: v for k, v in p.items()} for p in s['points']]) for s in series]
    (HERE / 'public_series.json').write_text(json.dumps(out_s, indent=1, ensure_ascii=False) + '\n')
    cols = ['cand', 'post', 'first_time', 'src', 'own', 'result', 'end', 'step', 'unit', 'seconds', 'score', 'alive_own', 'alive_opp', 'error']
    rows = []
    for d in details:
        src = d['first_path'].replace('experiments/', '').replace('/recovered/', ':')
        rows.append(json.dumps([d['cand'], d['post'], round(d['first_time']), src, d['own'], d['result'], d['end'], d['step'], d['unit'],
                                d['seconds'], d['score'], d['alive_own'], d['alive_opp'], d['error']], ensure_ascii=False))
    (HERE / 'public_games.json').write_text('{"columns": ' + json.dumps(cols) + ',\n "rows": [\n' + ',\n'.join(rows) + '\n]}\n')
    scratch = os.environ.get('CALIB_SCRATCH')
    if scratch:
        Path(scratch).mkdir(parents=True, exist_ok=True)
        (Path(scratch) / 'public_details.json').write_text(json.dumps(details, indent=0, ensure_ascii=False) + '\n')
    print('files', len(files), 'series', len(series), 'unique details', len(details))
    for s in series:
        p0, p1 = s['points'][0], s['points'][-1]
        print(f"{s['id']:34s} {s['cand']:8s} {len(s['points']):3d} pts  {time.strftime('%m-%d %H:%M', time.localtime(p0['time']))}"
              f" n={p0['n']:3d} r={p0['rating']:.1f} -> {time.strftime('%m-%d %H:%M', time.localtime(p1['time']))} n={p1['n']:3d} r={p1['rating']:.1f}"
              f" {p1['win']}-{p1['loss']}-{p1['draw']}")


if __name__ == '__main__':
    main()
