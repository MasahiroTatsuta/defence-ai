"""FR1の候補ZIPを作る（POSTしない、凍結しない）。土台はG2Hの提出ZIP（submissions/learnerr0_g2h_v120_20261204_experimental.zip、SHA a5a5dace…、28 flat）。
G2Hの提出ZIPと違うのは s1_adapter.py（FR1の段と旗を追加）・s1_arm.py（FULL_RULE と部分の旗を追加）と、新しい fr1_reference.py だけ。
agent本体（R8ContestPyAgentSample01.py、2hook入り）・__init__.py（必須4関数）・他の判断モジュール・重み・設定はG2Hと同一bytes。
出力：/private/tmp/claude-501/s/948434886420/scratchpad/fr1/FR1_candidate.zip と results/candidate_manifest.json。
旗offの同値（FULL_RULE=false でG2Hと同じ行動・判断）は test_replay.py が確かめる。"""
import ast, hashlib, io, json, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/'submissions/learnerr0_g2h_v120_20261204_experimental.zip'
BASE_SHA = 'a5a5dacef070d6dde28083086e53752245af9dfc68648da58902abfdc0734e2c'
OUT_DIR = Path('/private/tmp/claude-501/s/948434886420/scratchpad/fr1')
SRC = HERE/'source'/'helpers'
REPLACED = ('s1_adapter.py', 's1_arm.py')
ADDED = ('fr1_reference.py',)
REQUIRED = ('getUserAgentClass', 'getUserAgentModelConfig', 'isUserAgentSingleAsset', 'getUserPolicy')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def build():
    raw = BASE.read_bytes()
    assert sha(raw) == BASE_SHA, 'G2H submission ZIP changed'
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        base = {n: z.read(n) for n in names}
    assert len(base) == 28 and all('/' not in n for n in names), 'G2H ZIP is expected to be 28 flat files'
    data = dict(base)
    for name in REPLACED + ADDED:
        data[name] = (SRC/name).read_bytes()
    for name, b in data.items():
        if name.endswith('.py'):
            ast.parse(b.decode(), feature_version=(3, 10))
    init = data['__init__.py'].decode()
    assert all('def %s' % f in init for f in REQUIRED), 'required functions missing'
    arm = data['s1_arm.py'].decode()
    assert 'FULL_RULE = True' in arm and all('%s = True' % f in arm for f in ('FR1_FIRE', 'FR1_MANEUVER', 'FR1_ALTITUDE', 'FR1_EVADE'))
    # G2Hの旗はそのまま（s1_arm.py のdocstringを除く行が、G2Hの行＋FR1の5行）
    g2h_lines = base['s1_arm.py'].decode().splitlines()[1:]
    assert arm.splitlines()[1:1 + len(g2h_lines)] == g2h_lines
    differs = sorted(n for n in data if base.get(n) != data[n])
    assert differs == sorted(REPLACED + ADDED), differs
    assert data['R8ContestPyAgentSample01.py'] == base['R8ContestPyAgentSample01.py']
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = OUT_DIR/'FR1_candidate.zip'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name, b in sorted(data.items()):
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 4, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o100644 << 16
            z.writestr(zi, b)
    out = buf.getvalue()
    dest.write_bytes(out)
    # 読み戻して確かめる
    with zipfile.ZipFile(dest) as z:
        back = {n: z.read(n) for n in z.namelist()}
        assert z.testzip() is None
    assert back == data and all('/' not in n for n in back)
    manifest = dict(status='implemented_unqualified', candidate=str(dest), sha256=sha(out), bytes=len(out), members=len(data),
                    base_zip=str(BASE.relative_to(ROOT)), base_zip_sha256=BASE_SHA, differs_from_base=differs,
                    members_sha256={n: sha(b) for n, b in sorted(data.items())}, size_limit_bytes=64 * 1024 * 1024,
                    agent_file_bytes_equal_G2H=True, checkpoint_bytes_unchanged=data['model.pth'] == base['model.pth'],
                    native_verified=False, performance_verified=False, submission_ready=False, posted=False)
    (HERE/'results').mkdir(exist_ok=True)
    (HERE/'results'/'candidate_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(json.dumps({k: manifest[k] for k in ('candidate', 'sha256', 'bytes', 'members', 'differs_from_base')}, ensure_ascii=False))


if __name__ == '__main__':
    build()
