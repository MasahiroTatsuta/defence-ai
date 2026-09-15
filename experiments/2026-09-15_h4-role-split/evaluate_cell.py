import math, statistics
from collections import Counter

# 各条件Red100戦＋Blue100戦。2条件で計400戦。下の疎通4戦は集計外。
N = 100
manifest.update(num_per_color=N, jobs=4)
(OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2))

def run(command, logfile):
    with logfile.open('w') as log:
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, bufsize=1) as proc:
            for line in proc.stdout:
                print(line, end='', flush=True)
                log.write(line)
            code = proc.wait()
    if code:
        raise RuntimeError(f'終了コード{code}: {logfile}')

def valid_scores(scores):
    return (isinstance(scores, dict) and all(
        isinstance(scores.get(c), (int, float)) and math.isfinite(scores[c])
        for c in ('Red', 'Blue')))

# 全条件・両陣営で疎通。終了コード0でも結果JSON内のエラーを確認する。
for label, agent in AGENTS.items():
    for color in ('Red', 'Blue'):
        dest = OUT / 'preflight' / label / color
        run([PY, 'validate.py', '--myagent-module-path', str(agent),
             '--opponent-module-path', 'Agents/BenchMark', '--color', color,
             '--num-validation', '1', '--make-log', '1', '--result-dir', str(dest)],
            OUT / f'preflight_{label}_{color}.txt')
        r = json.loads((dest / '0/validation_results.json').read_text())
        details = list(r['details'].values())
        if r.get('status') != 'success' or len(details) != 1:
            raise RuntimeError(f'疎通失敗: {label}/{color}。{dest}を確認してください。')
        d = details[0]
        if (d.get('error') or d.get('red_error_message') or d.get('blue_error_message')
                or not valid_scores(d.get('scores'))):
            raise RuntimeError(f'疎通結果にエラー: {label}/{color}')

def read_complete(path, n):
    r = json.loads(path.read_text())
    rows = r['matches']
    bad = [m for m in rows if m.get('crashed') or m.get('error')
           or m.get('red_error_message') or m.get('blue_error_message')
           or m.get('status') != 'success' or not valid_scores(m.get('scores'))
           or m.get('outcome') not in ('win', 'loss', 'draw')]
    if len(rows) != 2*n or Counter(m.get('color') for m in rows) != {'Red': n, 'Blue': n} or bad:
        raise RuntimeError(f'{path.name}: 件数不足またはエラー{len(bad)}件。採用判定を中止します。')
    return rows

def stats(rows):
    values = [m['scores'][m['color']] for m in rows]
    return {'n': len(values), 'mean': statistics.mean(values),
            'se': statistics.stdev(values) / math.sqrt(len(values)),
            'outcomes': dict(Counter(m['outcome'] for m in rows)),
            'end_reasons': dict(Counter(m.get('endReason') for m in rows))}

results = {}
for label, agent in AGENTS.items():
    result_path = OUT / f'{label}.json'
    run([PY, 'kaggle_nb/run_matches.py', '--myagent-module-path', str(agent),
         '--opponent-module-path', 'Agents/BenchMark', '--num', str(N), '--jobs', '4',
         '--colors', 'Red,Blue', '--make-log', '0',
         '--work-dir', str(OUT / ('batch_' + label)), '--json-out', str(result_path)],
        OUT / f'{label}.txt')
    rows = read_complete(result_path, N)
    results[label] = {c: stats([m for m in rows if m['color'] == c]) for c in ('Red', 'Blue')}
    results[label]['total'] = stats(rows)

a, b = (results[k]['total'] for k in ('A_current', 'B_h4'))
diff = b['mean'] - a['mean']
se_diff = math.hypot(a['se'], b['se'])
if se_diff == 0:
    verdict = '分散ゼロのため通常のSE判定は保留。結果を確認する。'
elif diff >= 2*se_diff:
    verdict = 'H4は改善候補。別の独立200戦ずつで確認してから採用する。'
elif diff <= -2*se_diff:
    verdict = 'このH4試作は悪化。採用しない。'
else:
    verdict = '差を区別できない。現行を維持する。'
report = {'results': results, 'B_minus_A': diff, 'difference_se': se_diff,
          'approx_95pct_interval': [diff - 1.96*se_diff, diff + 1.96*se_diff],
          'verdict': verdict}
(OUT / 'comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
for label, groups in results.items():
    for color, s in groups.items():
        print(f"{label:10} {color:5} n={s['n']} 平均={s['mean']:.4f} ±SE={s['se']:.4f} {s['outcomes']}")
print(f'差 B−A = {diff:+.4f} ± {se_diff:.4f} SE')
print(verdict)
print('結果フォルダ:', OUT)
