"""R1の一致検査（Kaggle CPU、配布v1.2.0の環境、学習・GPU・対戦なし）。
(1) Datasetの全member（4,981試合の calls.jsonl.xz と台帳）のSHAを pack_manifest の値と照合する。
(2) 標本の試合ごとに、r1lib と同じ組み立て（提出ZIPのNN、model.eval、観測を1件ずつ積む、LSTM状態を1手ずつ渡す）で B=1 の forward を行い、
    出力（codec.pack）のSHAが、記録時のPolicy.stepのforward出力のSHA（行の nn_sha256）と全行で一致することを確かめる。
(2b) 診断：標本の先頭2陣営は、記録時と同じ提出Policy（getUserPolicy の CpuPolicy.step、forwardの出力を記録時と同じ形で捕まえる）でも全行を流し、
    そのSHAが nn_sha256 と一致するか（環境が記録時と同じか）と、r1lib の B=1 出力との数値の差を記録する（判定は (1)(2)(3) だけ）。
(3) 同じ試合を r1lib.sequence_outputs（学習と同じバッチ計算：1陣営の機体をまとめる、複数試合をまとめる）で計算し、
    記録した行動の log π が (2) の B=1 と一致する（最大の差を記録、許容1e-4）ことを確かめる。
判定は出力だけで、Agent・提出物には接続しない。"""
import gzip,hashlib,io,json,lzma,os,sys,time,zipfile
from pathlib import Path


def sha_stream(f):
    h=hashlib.sha256()
    for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()


class Data:
    """Datasetは、無圧縮ZIPのまま置かれる場合と、Kaggleが展開した場合の両方を受け付ける。どちらでも全memberのSHAを照合する。"""
    def __init__(self,root,manifest,decompressed=None):
        self.zips={};self.files={};self.decompressed=dict(decompressed or {})
        want={n:h for p in manifest['parts'] for n,h in p['members_sha256'].items()}
        zips=[p for p in Path(root).rglob('r1_data_part*.zip')]
        if zips:
            for z in zips:
                part=[p for p in manifest['parts'] if p['name']==z.name];assert len(part)==1 and z.stat().st_size==part[0]['bytes'],z
                zf=zipfile.ZipFile(z);assert set(zf.namelist())==set(part[0]['members_sha256'])
                for n in zf.namelist():self.zips[n]=zf
            assert set(self.zips)==set(want)
        else:
            found={};index={}
            for p in Path(root).rglob('*'):
                if p.is_file():index.setdefault(p.name,[]).append(p)
            for n in want:
                parts=Path(n).parts;cands=[p for p in index.get(parts[-1],[]) if p.parts[-len(parts):]==parts]
                if not cands and n in self.decompressed:
                    # Kaggleは取り込み時に .gz を展開して置く（index.json.gz → index.json）。展開後の中身のSHA（Hostで計算）で照合する
                    plain=Path(n).with_suffix('').parts;cands=[p for p in index.get(plain[-1],[]) if p.parts[-len(plain):]==plain]
                assert len(cands)==1,n
                found[n]=cands[0]
            self.files=found
        self.checked=0
        self.checked_decompressed=0
        for n,h in want.items():
            if self.files and self.files[n].name!=Path(n).name:
                with self.open(n) as f:assert sha_stream(f)==self.decompressed[n],n
                self.checked_decompressed+=1
            else:
                with self.open(n) as f:assert sha_stream(f)==h,n
            self.checked+=1
        self.layout='zip' if self.zips else 'extracted'
    def open(self,n):
        return self.zips[n].open(n) if self.zips else open(self.files[n],'rb')


def side_rows(data,member,module):
    """1試合の1陣営（module）の行：(agent, obs, action[5], nn_sha256, cold)。header の spaces も返す。"""
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import r1lib
    header=None;out=[]
    with data.open(member) as raw,lzma.open(raw,'rt',encoding='utf-8') as f:
        for line in f:
            r=json.loads(line)
            if r['kind']=='header':header=r;continue
            if r['kind']!='step' or r['module']!=module:continue
            args=r1lib.unpack(r['input']);action=r1lib.unpack(r['action']);assert args[4]==r['agent'] and r['neural'] and len(action)==1
            out.append(dict(agent=r['agent'],obs=args[0],action=[int(action[0][k]) for k in r1lib.COMPONENTS],nn=r['nn_sha256'],cold=bool(r['cold'])))
    import base64,pickle
    return pickle.loads(base64.b64decode(header['spaces'],validate=True)),out


def policy_path(module_pkg,spaces,rows,header_args):
    """記録時と同じ提出Policyで1行ずつ step し、各行のforward出力（policy logits）と、そのpackのSHAを返す。"""
    import torch
    from codec import pack,digest
    cls=module_pkg.R8ContestTorchNNSampleForHandyRL.R8ContestTorchNNSampleForHandyRL;original=cls.forward;captured={}
    def forward(self,*a,**k):
        out=original(self,*a,**k);captured['nn']=pack(out);captured['policy']=out['policy'].detach().clone();return out
    cls.forward=forward
    try:
        policy=module_pkg.getUserPolicy(header_args);policy.reset();shas=[];logits=[]
        for r in rows:
            captured.clear();policy.step(r['obs'],0.,False,{},r['agent'],spaces[0][r['agent']],spaces[1][r['agent']])
            shas.append(digest(captured['nn']));logits.append(captured['policy'])
    finally:cls.forward=original
    return shas,logits


def main(root,manifest_path,samples_path,package,dest,decompressed_path=None):
    import numpy as np,torch
    torch.set_num_threads(1)
    started=time.monotonic()
    sys.path.insert(0,str(Path(package).parent));sys.path.insert(0,str(Path(__file__).resolve().parent))
    import importlib,r1lib
    from codec import pack,digest
    manifest=json.loads(Path(manifest_path).read_text());samples=json.loads(Path(samples_path).read_text())['samples']
    data=Data(root,manifest,json.loads(Path(decompressed_path).read_text()) if decompressed_path else None);sha_seconds=time.monotonic()-started
    module=importlib.import_module(Path(package).name+'.R8ContestTorchNNSampleForHandyRL')
    cfg=json.loads((Path(package)/'model_config.json').read_text());weight=Path(package)/'model.pth'
    model=None;report=[];batch_pool=[];worst_batched=0.;exact=0;total=0
    for s in samples:
        spaces,rows=side_rows(data,s['member'],s['module']);assert len(rows)==s['rows'],(s,len(rows))
        if model is None:
            agent=rows[0]['agent'];model=r1lib.build_model(module,spaces[0][agent],spaces[1][agent],cfg,str(weight),'cpu')
        diag=None
        if len(report)<2:
            pkg=importlib.import_module(Path(package).name);importlib.import_module(Path(package).name+'.R8ContestTorchNNSampleForHandyRL')
            pshas,plogits=policy_path(pkg,spaces,rows,{})
            diag=dict(policy_nn_sha256_exact=sum(a==r['nn'] for a,r in zip(pshas,rows)),rows=len(rows))
        seqs={};hidden={};b1={};ok=0;first_bad=None;pdiff=0.;psame=0
        with torch.no_grad():
            for i,r in enumerate(rows):
                a=r['agent'];seq=seqs.setdefault(a,dict(agent=a,obs=[],action=[],train=[]))
                seq['obs'].append(r['obs']);seq['action'].append(r['action']);seq['train'].append([True]*5)
                h=hidden.get(a)
                if h is None:h=model.core_recurrent_block.init_hidden([1])
                out=model(r1lib.stack([r['obs']],'cpu'),h);hidden[a]=out['hidden']
                mine=digest(pack(out));same=mine==r['nn'];ok+=same
                if diag is not None:pdiff=max(pdiff,float((out['policy']-plogits[i]).abs().max()));psame+=mine==pshas[i]
                if not same and first_bad is None:first_bad=i
                lg=r1lib.component_logits(model,out['policy'])
                b1.setdefault(a,[]).append([float(torch.log_softmax(lg[k],-1)[0,r['action'][j]]) for j,k in enumerate(r1lib.COMPONENTS)])
        exact+=ok;total+=len(rows)
        seqlist=list(seqs.values())
        with torch.no_grad():o=r1lib.sequence_outputs(model,seqlist,'cpu')
        diff=0.;finite=True
        for bi,seq in enumerate(seqlist):
            ref=torch.tensor(b1[seq['agent']]);got=o['logp'][bi,:len(seq['obs'])]
            finite&=bool(torch.isfinite(got).all()) and bool(torch.isfinite(ref).all());diff=max(diff,float((got-ref).abs().max()))
        worst_batched=max(worst_batched,diff);batch_pool.append((seqlist,b1))
        if diag is not None:diag.update(r1lib_b1_vs_policy_max_abs_logit_diff=pdiff,r1lib_b1_sha_equal_policy_rows=psame)
        report.append(dict(sample=s,rows=len(rows),agents=len(seqlist),b1_nn_sha256_exact=ok,first_mismatch_row=first_bad,side_batched_max_abs_logp_diff=diff,all_logp_finite=finite,policy_path_diagnostic=diag))
        print('OUT',s['experiment'],s['card_id'],s['module'],len(rows),'exact',ok,'batched diff',diff,flush=True)
    # 学習と同じく複数試合をまとめたバッチ（8試合ずつ）
    multi=0.
    for k in range(0,len(batch_pool),8):
        group=batch_pool[k:k+8];seqlist=[q for g,_ in group for q in g];refs=[b1[q['agent']] for g,b1 in group for q in g]
        with torch.no_grad():o=r1lib.sequence_outputs(model,seqlist,'cpu')
        for bi,(q,ref) in enumerate(zip(seqlist,refs)):multi=max(multi,float((o['logp'][bi,:len(q['obs'])]-torch.tensor(ref)).abs().max()))
    passed=exact==total and worst_batched<=1e-4 and multi<=1e-4 and all(r['all_logp_finite'] for r in report)
    out=dict(status='passed' if passed else 'failed',dataset_layout=data.layout,dataset_members_sha_verified=data.checked,dataset_members_verified_by_decompressed_sha=data.checked_decompressed,dataset_sha_seconds=sha_seconds,
             samples=len(samples),rows=total,b1_nn_sha256_exact_rows=exact,side_batched_max_abs_logp_diff=worst_batched,multi_match_batched_max_abs_logp_diff=multi,tolerance=1e-4,
             torch_version=torch.__version__,numpy_version=np.__version__,threads=torch.get_num_threads(),wall_seconds=time.monotonic()-started,per_sample=report)
    Path(dest).write_text(json.dumps(out,indent=1)+'\n')
    print('OUT r1_check',out['status'],exact,'/',total,worst_batched,multi,flush=True)
    assert passed,'R1 consistency check failed (all evidence saved)'


if __name__=='__main__':main(*sys.argv[1:7])
