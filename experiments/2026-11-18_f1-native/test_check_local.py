"""Notebook内の検査（helpers/s1_check.py → verify_reference.check_match）を、S2探索で実際に記録されたS1aの試合（Gブロック）で手元実行する。
(1) S1aの記録をそのまま基準S1aとして検査 → 合格（targetを一度も変えていない）
(2) 同じ記録をF1の形へ変換（NNの標的がx<90kmの有効な航跡の行の一部で、同じ対象への飛行中の弾があったことにしてtargetを0にする）→ 合格
(3) 変換した記録の1行だけ規則に反する取り消しを入れる → 不合格
実データの合法入力・NN行動・turnの検査を通しつつ、F1の分岐が動くことを確かめる。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import f1_reference as f1
from s1_check import verify
S2=ROOT/'experiments/2026-11-17_s2-exploration'


def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def to_f1(data):
    out=[];vetoes=0;candidates=0
    for i,r in enumerate(data):
        r=json.loads(json.dumps(r));nn=r['nn_action'];enemies=r['input']['enemies'];k=nn['target']-1
        rec=dict(applied=False,nn_target=nn['target'],track_index=None,exempt=None,inflight=None,reason=None)
        if 0<=k<len(enemies):
            rec['track_index']=k;rec['exempt']=f1.possible_escort(enemies[k][0])
            if not rec['exempt']:
                candidates+=1;same=(i%3==0)  # 変換用の仮定：3行に1行は同じ対象への飛行中の弾がある
                rec['inflight']=[[0,0,False],[1,0,same]]
                r['f1_probe']=dict(candidate_id='c'*16,candidate_nil=False,inflight=[dict(friend=0,slot=0,id='a'*16,nil=False,mode='GUIDED',target_p=None),
                                                                                    dict(friend=1,slot=0,id=('c' if same else 'b')*16,nil=False,mode='SELF',target_p=enemies[k][0])])
        veto,index,reason=f1.decide(nn['target'],enemies,[x[2] for x in rec['inflight'] or []]);rec.update(applied=veto,reason=reason)
        r['decision']['f1']=rec
        if veto:
            r['applied_action']['target']=0;vetoes+=1
        out.append(r)
    return out,vetoes,candidates


def main():
    acc=read(S2/'accepted/exploration_3.json');card=next(c['card'] for c in acc['checks'] if c['card']['block']=='G' and c['card']['variant']=='S1a')
    src=Path(acc['output_root'])/'matches'/card['card_id'];tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='S1a')))
    a=verify(tmp);assert a['status']=='passed' and a['F1_rules']['rows']==a['records'] and a['F1_rules']['f1_records']==0
    data,vetoes,candidates=to_f1(rows(tmp/'s1_legal.jsonl.xz'));assert vetoes>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='F1')));write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['F1_rules']['vetoed']==vetoes and b['F1_rules']['candidates']==candidates and b['F1_rules']['f1_records']==b['records']
    # 1行だけ規則に反する取り消し（例外の航跡・取り消し条件なしの行でtargetを0にする）
    bad=json.loads(json.dumps(data));i=next(i for i,r in enumerate(bad) if r['nn_action']['target']>0 and not r['decision']['f1']['applied'])
    bad[i]['applied_action']['target']=0;write_stream(tmp,bad)
    try:verify(tmp);raise SystemExit('violation not detected')
    except AssertionError:pass
    print(dict(status='passed',source_match=card['card_id'],rows=a['records'],S1a_baseline_F1_rules=a['F1_rules'],converted_F1_rules=b['F1_rules']))


if __name__=='__main__':main()
