"""各Notebookのepisodeを先行2群/全4群で検査。旧コードは保存。"""
import sys
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'2026-11-02_pmix-live-backend'))
import episode_audit_split as prior

ARMS=('Ctrain','Pmix','Pmix-route0','Pmix-route4')

def inspect(outputs,stage):
    if stage not in ('paired','all'):raise ValueError('invalid stage')
    expected=ARMS[:2] if stage=='paired' else ARMS
    if set(outputs)!=set(expected):raise ValueError('unexpected arm set')
    if stage=='all':return prior.audit(outputs)
    # prior.auditは4群を必須とするため、先行2群のみ処理する候補は別途実装する。
    raise NotImplementedError('paired native episode verifier not wired; no route release')
