"""研究全体のprotocol保持上界を確認。回収原票と転送dataは各data予約へ計上済み。"""
from common import HERE,ROOT,save

def check():
    roots=[p for p in (ROOT/'experiments').iterdir() if p.is_dir() and ('_o1-' in p.name or '_pmix-' in p.name or p.name=='2026-10-27_full-pipeline-budget')]
    size=sum(p.stat().st_size for root in roots for p in root.rglob('*') if p.is_file() and 'recovered' not in p.parts and '__pycache__' not in p.parts and not ('transfer' in p.parts and p.suffix=='.bundle'))
    cap=256*1024**2;future=8*1024**2
    result=dict(status='passed' if size+future<=cap else 'not_passed',retained_protocol_bytes=size,next_protocol_allowance_bytes=future,cap_bytes=cap,transfer_data_charged_separately=True)
    save(HERE/'metadata_cap_report.json',result)
    if result['status']!='passed':raise RuntimeError('whole Pmix protocol256MiB reservation exhausted; preserve originals and replan before next POST')
    return result
