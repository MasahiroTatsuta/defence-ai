"""レビュー用ZIP作成。提出ZIPは同一R0を収録、競技投稿なし。"""
import hashlib
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PUBLIC=ROOT/'experiments/2026-11-12_public-ready-patches'


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    out=HERE/'artifacts/next_strategy_budget_public_patches_20261112_final_review.zip'
    # Check before any mutation: rerunning a completed packager must not alter its receipt.
    assert not out.exists(),'refuse overwriting an issued review archive'
    check=json.loads((HERE/'verification.json').read_bytes())
    assert check['status']=='all_required_local_checks_passed'
    completion=dict(status='cause_public_patches_budget_strategy_handoff_completed',at=datetime.now(timezone.utc).isoformat(),
        current_selected='R0',new_matches=0,new_GPU_seconds=0,new_Source=0,new_POST=0,competition_submission=False,
        next_budget_execution_released=False,analysis_verification_sha256=sha((HERE/'verification.json').read_bytes()),
        next_budget_sha256=sha((HERE/'next_budget.json').read_bytes()),
        public_verification_sha256=sha((PUBLIC/'verification.json').read_bytes()),
        result='D0 diagnostic fits current caps; N1 full study requires GPU cap and absolute deadline changes before new qualification')
    (HERE/'completion.json').write_text(json.dumps(completion,ensure_ascii=False,indent=2)+'\n')
    selected=[]
    for folder in (HERE,PUBLIC):
        selected.extend(p for p in folder.iterdir() if p.is_file() and p.suffix in ('.md','.json','.csv','.py')
                        and p.name not in ('artifact_manifest.json','git_receipt.json'))
    selected.extend(p for p in (PUBLIC/'recovered').iterdir() if p.is_file())
    selected.extend(ROOT/n for n in ('docs/HANDOFF.md','docs/AGENT_TRANSFER.md','docs/STRATEGY_BACKLOG.md',
                                     'tools/handoff_status.py','AGENTS.md','docs/RULES.md',
                                     'submissions/learnerr0_v120_20261112_ready.zip'))
    for folder,names in {
        '2026-11-12_half-performance':('result.md','completion.json','delivery_manifest.json','independent_check.json','supplemental_independent_check.json','exploration_gate.json'),
        '2026-11-12_residual-half':('result.md','independent_check.json','source_binding.json'),
        '2026-11-12_expert-cause':('result.md','mechanism_summary.json'),
    }.items():selected.extend(ROOT/'experiments'/folder/n for n in names)
    assert len(set(selected))==len(selected)
    payload={str(p.relative_to(ROOT)):p.read_bytes() for p in sorted(selected)}
    for name,data in payload.items():
        if name.endswith('.zip'):continue
        text=data.decode()
        pattern=r'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_-]{12,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----|[?&](?:X-Amz|X-Goog)-Signature=[0-9a-fA-F]{16,}'
        assert not re.search(pattern,text),'secret-shaped content in '+name
    raw_R0=payload['submissions/learnerr0_v120_20261112_ready.zip']
    assert sha(raw_R0)=='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
    payload['REVIEW_README.txt']=('不採用原因・公開2原票・次案全工程予算・Claude Code引き継ぎのレビュー。\n'
        'docs/HANDOFF.md と docs/STRATEGY_BACKLOG.md から参照。N1は未実装/未実行/未解放。\n'
        '収録提出ZIPは既存R0同一bytes。外側ZIPは競技提出用ではありません。\n'
        '全実験原票・重み・全seed監査は元Mac/対応Kaggle保存版に保持。これはGit cloneや全原票転送の代替ではありません。\n').encode()
    member_proof={n:dict(bytes=len(d),sha256=sha(d)) for n,d in payload.items()}
    payload['REVIEW_MEMBERS.json']=(json.dumps(member_proof,ensure_ascii=False,indent=2)+'\n').encode()
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for name,data in sorted(payload.items()):
            info=zipfile.ZipInfo(name,(2026,11,12,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16
            archive.writestr(info,data)
    with zipfile.ZipFile(out) as archive:
        assert archive.testzip() is None and set(archive.namelist())==set(payload)
        for name,data in payload.items():assert archive.read(name)==data
    # This study and public patch roots + changed shared files fit the prior 32 MiB allocation.
    actual=sum(p.stat().st_size for root in (HERE,PUBLIC) for p in root.rglob('*') if p.is_file())
    shared=sum((ROOT/n).stat().st_size for n in ('docs/HANDOFF.md','docs/AGENT_TRANSFER.md','docs/STRATEGY_BACKLOG.md','tools/handoff_status.py'))
    assert actual+shared+2*1024**2<32*1024**2
    receipt=dict(status='archive_all_members_CRC_and_inner_R0_SHA_verified',path=str(out),bytes=out.stat().st_size,
        sha256=sha(out.read_bytes()),members=len(payload),current_study_actual_bytes=actual,
        shared_handoff_files_bytes=shared,additional_metadata_headroom_bytes=2*1024**2,reserved_bytes=32*1024**2,
        selected_submission_SHA=sha(raw_R0),completion_sha256=sha((HERE/'completion.json').read_bytes()),
        new_training=False,new_matches=0,full_raw_retained_locally=True,competition_submission=False)
    (HERE/'artifact_manifest.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(receipt,ensure_ascii=False))


if __name__=='__main__':main()
