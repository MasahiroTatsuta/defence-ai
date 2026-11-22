"""R1 学習後の関門（experiments/2026-11-21_gpu-retrain/design.md 7-2、GPUの初回POST前に固定）。受理済みの gpu_train_0 の train_result.json と load_check.json だけで決める。
1. 保留分の P（最後の評価）が正で t ≥ 2.0　2. 保留分のKL（1手あたり）が 0.005 以上 0.10 以下　3. 315テンソル・有限・提出Policyとして読込（load_check 合格）
3つとも成立 → 'evaluate'（探索540へ）、どれかが不成立 → 'stop_R1'。"""
import json,math
from common import HERE,read,save,stamp
T_MIN,KL_MIN,KL_MAX=2.0,0.005,0.10


def gate(report):
    t=report['train'];last=[e for e in t['log'] if 'holdout' in e][-1]['holdout'];lc=report['load_check']
    c1=math.isfinite(last['P']) and last['P']>0 and math.isfinite(last['t']) and last['t']>=T_MIN
    c2=math.isfinite(last['kl_per_step']) and KL_MIN<=last['kl_per_step']<=KL_MAX
    c3=lc['status']=='passed' and lc['tensors']==315 and lc['model_sha256']==t['model_sha256']
    return dict(verdict='evaluate' if c1 and c2 and c3 else 'stop_R1',holdout=last,conditions=dict(P_positive_t_ge_2=c1,kl_in_range=c2,loads_as_policy=c3),
                thresholds=dict(t_min=T_MIN,kl_min=KL_MIN,kl_max=KL_MAX),steps=t['steps'],seconds=t['seconds'],model_sha256=t['model_sha256'],
                criterion='experiments/2026-11-21_gpu-retrain/design.md section 7-2 (fixed before the first GPU POST)')


if __name__=='__main__':
    out=dict(gate(read(HERE/'accepted/gpu_train_0.json')),at=stamp());save(HERE/'gate.json',out);print(json.dumps(out,indent=1))
