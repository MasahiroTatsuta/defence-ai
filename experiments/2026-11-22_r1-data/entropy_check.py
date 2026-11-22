"""R0のNNの行動分布の広がり（成分ごとのエントロピー／最大値、最大確率）を、記録した試合の入力で測る。診断のみ（判定に使わない）。
使い方：python entropy_check.py <W1提出ZIPを展開したpackage名> <model_config.json> <model.pth> <match_dir>..."""
import json, math, statistics as st, sys, importlib
from pathlib import Path
import torch
import r1lib


def main():
    pkg, cfg_path, weight = sys.argv[1:4]; dirs = [Path(p) for p in sys.argv[4:]]
    mod = importlib.import_module(pkg + '.R8ContestTorchNNSampleForHandyRL'); cfg = json.loads(Path(cfg_path).read_text())
    model = None; stats = {k: [] for k in r1lib.COMPONENTS}
    for d in dirs:
        spaces, seqs = r1lib.read_match(d / 'calls.jsonl.xz'); a = seqs[0]['agent']
        if model is None:
            model = r1lib.build_model(mod, spaces[0][a], spaces[1][a], cfg, weight)
        B = len(seqs); hidden = model.core_recurrent_block.init_hidden([B])
        with torch.no_grad():
            for t in range(max(len(s['obs']) for s in seqs)):
                live = [b for b, s in enumerate(seqs) if t < len(s['obs'])]
                out = model(r1lib.stack([s['obs'][min(t, len(s['obs']) - 1)] for s in seqs], 'cpu'), hidden); hidden = out['hidden']
                lg = r1lib.component_logits(model, out['policy'])
                for k in r1lib.COMPONENTS:
                    l = torch.log_softmax(lg[k], -1); p = l.exp(); n = torch.isfinite(lg[k]).sum(-1)
                    H = -(torch.where(p > 0, p * l, torch.zeros_like(p))).sum(-1)
                    for b in live:
                        if n[b] > 1:
                            stats[k].append((p[b].max().item(), H[b].item() / math.log(n[b].item()), n[b].item()))
    out = {k: dict(rows=len(v), max_prob_mean=st.mean(x[0] for x in v), max_prob_p90=sorted(x[0] for x in v)[int(.9 * len(v))],
                   entropy_over_max_mean=st.mean(x[1] for x in v), entropy_over_max_p10=sorted(x[1] for x in v)[int(.1 * len(v))],
                   legal_options_mean=st.mean(x[2] for x in v)) for k, v in stats.items() if v}
    print(json.dumps(dict(matches=len(dirs), components=out), indent=1))


if __name__ == '__main__':
    main()
