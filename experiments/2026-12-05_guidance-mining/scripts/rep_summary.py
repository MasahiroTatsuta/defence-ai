"""再現：各データで、支援機（NNの乱択のまま）の発射後9秒の背向け（90°以上）対 機首60°未満の、W60/W120の結果（analyze8と同じ層・同じ式）。"""
import json,sys,subprocess
G='/private/tmp/claude-501/s/948434886420/scratchpad/guid'
for tag in sys.argv[1:]:
    print('=====',tag)
    out=subprocess.run(['/Users/masahiro/dev/defence-ai/.venv/bin/python',G+'/analyze8.py',f'{G}/{tag}_missiles2.json',f'{G}/{tag}_deaths.json'],capture_output=True,text=True)
    lines=out.stdout.splitlines()
    keep=False
    for l in lines:
        if not l.startswith('  '):keep=l.startswith('support')
        if keep:print(l)
    if out.stderr:print(out.stderr[-800:])
