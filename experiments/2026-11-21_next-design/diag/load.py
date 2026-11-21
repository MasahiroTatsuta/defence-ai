"""W1探索・追試の受理済み試合を読む共通部（判定後の診断、新対戦0）。"""
import json,lzma
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
DIRS=[ROOT/'experiments/2026-11-20_w1-exploration',ROOT/'experiments/2026-11-20_w1-confirmation']
def matches(variant=None):
    for d in DIRS:
        plan=json.load(open(d/'plan.json'))
        for job in plan['jobs']:
            rep=json.load(open(d/'accepted'/(job['id']+'.json')))
            for card,ch in zip(job['cards'],rep['checks']):
                if variant and card['variant']!=variant:continue
                yield card,ch,Path(rep['output_root'])/'matches'/card['card_id']
def rows(p):
    with lzma.open(p/'s1_legal.jsonl.xz','rt') as f:return [json.loads(l) for l in f]
def result(p):return json.load(open(p/'0/validation_results.json'))['details']['0']
