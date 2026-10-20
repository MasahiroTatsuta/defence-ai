"""前回GPU疎通のAPI回収合格と、Inputにある実出力の全bytesを照合。stdlib。"""
from io_utils import read,sha

def verify_smoke_input(root,gate):
    if gate['status']!='api_and_all_files_verified' or gate['mode']!='smoke' or gate['verified_matches']!=8 or gate['main_started']:
        raise ValueError('main requires recovered eight-match smoke')
    if sha(root/'smoke_verification.json')!=gate['receipt_sha256']:raise ValueError('GPU smoke receipt changed')
    inventory=read(root/'inventory.json')
    actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name!='inventory.json'}
    if set(inventory)!=actual:raise ValueError('smoke Input file set differs')
    for name,item in inventory.items():
        path=(root/name).resolve()
        if not path.is_relative_to(root.resolve()) or sha(path)!=item['sha256'] or path.stat().st_size!=item['bytes']:
            raise ValueError('smoke Input bytes changed: '+name)
    result=read(root/'smoke_verification.json')
    if result['status']!='passed' or result['matched_initial_scenarios']!=[0,1,2,3] or result['main_started']:
        raise ValueError('smoke Input native gate failed')
    for arm in ('A','B'):
        if result['arms'][arm]['completed_matches']!=4 or result['arms'][arm]['optimizer_updates']<32:raise ValueError('smoke arm incomplete')
    return dict(status='passed',receipt_sha256=gate['receipt_sha256'],files=len(inventory))
