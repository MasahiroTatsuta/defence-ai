"""R1：記録した試合からのオフライン微調整（優位度で重み付けした模倣、元のR0からのKLに罰則）。Kaggle GPU用、手元では小さな検査だけ。

設計：experiments/2026-11-21_gpu-retrain/design.md 2章。この版の固定事項（初回GPU POST前にrelease.jsonでSHAを固定する）：
- 陣営ごとの優位度 A＝得点−基準。基準は同じ腕・相手・色の、seedをまたいだ平均（side_samples の説明）。同じ試合の重複は1つにまとめる。
- 重み w＝min(exp(A/β), w_max)、学習データ全体で平均1に正規化。
- 損失＝−Σ w·[成分が学習対象]·log π(a|s) / Σ[学習対象] ＋ λ·mean KL(π‖π_R0)。λは測ったKLが κ を超えたら1.5倍、κ/1.5未満なら1/1.5倍。
  学習対象は、規則が上書きしていない成分（inventory.py）。
- 試合単位で保留分10%（sha256(実験/card_id)の先頭8桁 mod 10 == 0）。保留分の指標
  P＝Σ_試合 A_m·Σ_学習対象 (log π − log π_R0) ／ 学習対象の数、t は試合ごとの値の平均÷SE（試合でクラスタ）。
- モデルは eval() のまま（BatchNormの統計・dropoutは推論と同じ）。構造・315テンソルの名前と形は変えない。
"""
import argparse, gzip, hashlib, io, json, lzma, math, os, random, sys, time, zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np

import r1lib

R0_LINEAGE = {'self', 'R0', 'S1a', 'S1b', 'P1', 'W1', 'D2', 'F1', 'S2a', 'S2b', 'S2c', 'S2d'}


def holdout(m):
    return int(hashlib.sha256((m['experiment'] + '/' + m['card']['card_id']).encode()).hexdigest()[:8], 16) % 10 == 0


def side_samples(index, min_group=10):
    """台帳から、学習に使う陣営ごとの (試合, 陣営, 優位度)。

    - 同じseedで腕だけが違う試合は、規則が一度も違う行動を出さなければ全く同じ試合になる（乱数もseedで決まる）。
      同じ試合を二重に数えないよう、(実験, seed, 相手, 色, 得点, 行数, 上書き行数) が同じ陣営は1つにまとめる。
    - 基準は、同じ腕（variant）・相手・色の、seedをまたいだ平均（min_group陣営以上）。同じseedの組の平均を基準にすると、
      NNの乱択の当たり外れ（学習したい信号）まで打ち消すので使わない。少ない組は、相手がR0系なら0.5、それ以外は相手・色の平均。
    """
    seen = set(); rows = []
    for m in index:
        c = m['card']
        for s in m['sides']:
            variant = c['variant'] if s['module'] == 'SubmissionAgent' else c['opponent']
            opponent = c['opponent'] if s['module'] == 'SubmissionAgent' else c['variant']
            key = (m['experiment'], c['seed'], c['opponent'], s['team'], round(s['score'], 12), s['rows'], json.dumps(s['overridden_rows'], sort_keys=True))
            if key in seen:
                continue
            seen.add(key); rows.append((m, s, variant, opponent))
    group = defaultdict(list); loose = defaultdict(list)
    for m, s, v, o in rows:
        group[(v, o, s['team'])].append(s['score']); loose[(o, s['team'])].append(s['score'])
    out = []
    for m, s, v, o in rows:
        g = group[(v, o, s['team'])]
        if len(g) >= min_group:
            base = sum(g) / len(g); kind = 'variant_opponent_color_mean'
        elif o in R0_LINEAGE:
            base = 0.5; kind = 'R0_lineage_opponent_half'
        else:
            f = loose[(o, s['team'])]; base = sum(f) / len(f); kind = 'opponent_color_mean'
        out.append(dict(match=m, side=s, advantage=s['score'] - base, baseline_kind=kind, holdout=holdout(m)))
    return out


class Source:
    """calls.jsonl.xz を、展開済みdirまたはZIPのmemberから読む"""
    def __init__(self, roots):
        self.roots = list(roots); self.files = {}; self.zips = {}
        for r in roots:
            r = Path(r)
            if r.suffix == '.zip':
                z = zipfile.ZipFile(r)
                for n in z.namelist():
                    if n.endswith('calls.jsonl.xz'): self.files[n] = (r, n)
            else:
                for p in r.rglob('calls.jsonl.xz'):
                    self.files['/'.join(p.parts[-3:])] = (None, p)

    def open(self, m):
        key = f"{m['experiment']}/{m['card']['card_id']}/calls.jsonl.xz"; zp, n = self.files[key]
        if zp is None:
            data = Path(n).read_bytes()
        else:
            if zp not in self.zips: self.zips[zp] = zipfile.ZipFile(zp)
            data = self.zips[zp].read(n)
        assert hashlib.sha256(data).hexdigest() == m['files_sha256']['calls.jsonl.xz'], key
        return io.BytesIO(data)


def load_side(source, sample):
    spaces, seqs = r1lib.read_match(source.open(sample['match']), sample['side']['overridden'], sample['side']['module'])
    for s in seqs:
        s['advantage'] = sample['advantage']
    return spaces, seqs


_WORKER_SOURCE = None


def _init_worker(roots):
    global _WORKER_SOURCE
    _WORKER_SOURCE = Source(roots)


def _load_worker(sample):
    return load_side(_WORKER_SOURCE, sample)


def batches(samples, source, matches_per_batch, rng, workers=0):
    """workers>0 なら、試合の読み込み（xzの展開と観測の復元）を別プロセスで先読みする。順序・中身は workers=0 と同じ。"""
    order = list(samples); rng.shuffle(order)
    chunks = [order[i:i + matches_per_batch] for i in range(0, len(order), matches_per_batch)]
    pool = None
    if workers > 0:
        import concurrent.futures as cf, multiprocessing as mp
        pool = cf.ProcessPoolExecutor(workers, mp_context=mp.get_context('spawn'), initializer=_init_worker, initargs=(source.roots,))
        pending = [pool.submit(_load_worker, smp) for smp in chunks[0]] if chunks else []
    try:
        for c, chunk in enumerate(chunks):
            if pool is not None:
                loaded = [f.result() for f in pending]
                pending = [pool.submit(_load_worker, smp) for smp in chunks[c + 1]] if c + 1 < len(chunks) else []
            else:
                loaded = [load_side(source, smp) for smp in chunk]
            i = c * matches_per_batch; seqs = []; spaces = None; ids = []
            for j, (smp, (spaces, ss)) in enumerate(zip(chunk, loaded)):
                for s in ss: s['cluster'] = i + j; s['weight'] = smp.get('weight', 1.0)
                seqs += ss; ids.append(smp)
            yield spaces, seqs, ids
    finally:
        if pool is not None: pool.shutdown(cancel_futures=True)


def run(args):
    import torch
    torch.manual_seed(args.seed); rng = random.Random(args.seed)
    if str(args.device).startswith('cuda'):
        # 学習もeval()のまま（BN統計は推論と同じ）。cuDNNのLSTMはeval中のbackwardを拒むので、PyTorch本体のLSTM実装を使う（1層なのでLSTMのdropout設定は元々効かない）
        torch.backends.cudnn.enabled = False
    index = json.load(gzip.open(args.index, 'rt') if str(args.index).endswith('.gz') else open(args.index))  # Kaggleは index.json.gz を展開して置く
    samples = side_samples(index)
    train = [s for s in samples if not s['holdout']]; hold = [s for s in samples if s['holdout']]
    if args.limit_matches:
        train = train[:args.limit_matches]; hold = hold[:max(1, args.limit_matches // 4)]
    w_raw = [min(math.exp(s['advantage'] / args.beta), args.w_max) for s in train]; norm = sum(w_raw) / len(w_raw)
    for s, w in zip(train, w_raw): s['weight'] = w / norm
    source = Source(args.data); device = args.device
    mod = __import__(args.package + '.R8ContestTorchNNSampleForHandyRL', fromlist=['x'])
    cfg = json.loads(Path(args.model_config).read_text())
    first = load_side(source, train[0])[0]; agent = next(iter(first[0]))
    model = r1lib.build_model(mod, first[0][agent], first[1][agent], cfg, args.weight, device)
    reference = r1lib.build_model(mod, first[0][agent], first[1][agent], cfg, args.weight, device)
    for p in reference.parameters(): p.requires_grad_(False)
    names = {k: tuple(v.shape) for k, v in model.state_dict().items()}; assert len(names) == 315
    opt = torch.optim.Adam([p for p in model.parameters() if p.requires_grad], lr=args.lr)
    lam = args.kl_coef; log = []; started = time.time()

    def evaluate(rows):
        model.eval(); per = defaultdict(lambda: [0.0, 0, 0.0]); kl_sum = 0.0; kl_n = 0
        with torch.no_grad():
            for _, seqs, ids in batches(rows, source, args.matches_per_batch, random.Random(0), args.workers):
                out = r1lib.sequence_outputs(model, seqs, device, reference)
                d = (out['logp'] - out['ref_logp']) * out['train']
                for b, s in enumerate(seqs):
                    c = per[s['cluster']]; c[0] += float(d[b].sum()); c[1] += int(out['train'][b].sum()); c[2] = s['advantage']
                kl_sum += float((out['kl'].sum(-1) * out['valid']).sum()); kl_n += int(out['valid'].sum())
        vals = [a * (x / n) for x, n, a in per.values() if n > 0]
        mean = sum(vals) / len(vals); se = (sum((v - mean) ** 2 for v in vals) / (len(vals) - 1) / len(vals)) ** .5 if len(vals) > 1 else float('nan')
        return dict(matches=len(vals), P=mean, se=se, t=mean / se if se and se > 0 else float('nan'), kl_per_step=kl_sum / max(kl_n, 1))

    log.append(dict(stage='before', holdout=evaluate(hold), at=time.time() - started)); print(json.dumps(log[-1]), flush=True)
    step = 0
    for epoch in range(args.epochs):
        for _, seqs, ids in batches(train, source, args.matches_per_batch, rng, args.workers):
            out = r1lib.sequence_outputs(model, seqs, device, reference)
            w = torch.tensor([s['weight'] for s in seqs], device=device, dtype=torch.float32)  # 機体の系列ごと（同じ陣営の機体は同じ重み）
            tr = out['train'].float()
            nll = -(out['logp'] * tr * w[:, None, None]).sum() / tr.sum().clamp_min(1)
            kl = (out['kl'].sum(-1) * out['valid']).sum() / out['valid'].sum().clamp_min(1)
            loss = nll + lam * kl
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), args.clip); opt.step(); step += 1
            k = float(kl)
            if k > args.kappa: lam *= 1.5
            elif k < args.kappa / 1.5: lam /= 1.5
            lam = min(max(lam, 1e-4), 1e4)
            if step % args.log_every == 0:
                log.append(dict(stage='train', epoch=epoch, step=step, nll=float(nll), kl=k, lam=lam, at=time.time() - started)); print(json.dumps(log[-1]), flush=True)
            if args.max_seconds and time.time() - started > args.max_seconds: break
        log.append(dict(stage='epoch_end', epoch=epoch, step=step, holdout=evaluate(hold), at=time.time() - started)); print(json.dumps(log[-1]), flush=True)
        if args.max_seconds and time.time() - started > args.max_seconds: break
    state = {k: v.detach().cpu() for k, v in model.state_dict().items()}
    assert {k: tuple(v.shape) for k, v in state.items()} == names and all(torch.isfinite(v).all() for v in state.values() if v.is_floating_point())
    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    torch.save(state, out_dir / 'model.pth')
    result = dict(status='trained', args=vars(args), train_sides=len(train), holdout_sides=len(hold), steps=step,
                  model_sha256=hashlib.sha256((out_dir / 'model.pth').read_bytes()).hexdigest(), log=log, seconds=time.time() - started,
                  baseline_kinds={k: sum(s['baseline_kind'] == k for s in samples) for k in ('variant_opponent_color_mean', 'R0_lineage_opponent_half', 'opponent_color_mean')})
    (out_dir / 'train_result.json').write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n')
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--index', required=True); ap.add_argument('--data', nargs='+', required=True)
    ap.add_argument('--package', required=True); ap.add_argument('--model-config', required=True); ap.add_argument('--weight', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--device', default='cpu')
    ap.add_argument('--beta', type=float, default=0.1); ap.add_argument('--w-max', type=float, default=20.0)
    ap.add_argument('--kappa', type=float, default=0.05); ap.add_argument('--kl-coef', type=float, default=1.0)
    ap.add_argument('--lr', type=float, default=1e-5); ap.add_argument('--epochs', type=int, default=1); ap.add_argument('--clip', type=float, default=1.0)
    ap.add_argument('--matches-per-batch', type=int, default=8); ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--log-every', type=int, default=20); ap.add_argument('--workers', type=int, default=0); ap.add_argument('--limit-matches', type=int, default=0); ap.add_argument('--max-seconds', type=float, default=0)
    print(json.dumps(run(ap.parse_args()))[:2000])


if __name__ == '__main__':
    main()
