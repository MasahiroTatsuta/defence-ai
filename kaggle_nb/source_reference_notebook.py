"""埋込helper版4セルNotebookを、検証付き共通Input参照版へ変換する。

旧Notebook/保存版は書き換えない。新しい出力契約なので旧回収検査の証明は転用不可。
"""
import ast
import base64
import gzip
import hashlib
import json
from pathlib import Path
import tempfile

from kaggle_nb import shared_source


def payload_from_notebook(notebook: dict):
    first = notebook["cells"][0]["source"]
    first = "".join(first) if isinstance(first, list) else first
    tree = ast.parse(first)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
             and n.func.value.id == "base64" and n.func.attr == "b64decode"
             and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)]
    if len(calls) != 1:
        raise ValueError("一意な埋込payloadが必要")
    packed = base64.b64decode(calls[0].args[0].value, validate=True)
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(packed)) as stream:
        data = stream.read(shared_source.MAX_TOTAL_BYTES + 1)
    if len(data) > shared_source.MAX_TOTAL_BYTES:
        raise ValueError("payload容量上限")
    payload = json.loads(data)
    if set(payload) != {"SPEC", "JOB", "ALLOCATION", "HELPER_FILES", "IMPLEMENTATION_FILES", "GATES"}:
        raise ValueError("未対応payload契約")
    start = [i for i, n in enumerate(tree.body) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
             and ast.unparse(n.value.func) == "globals().update" and len(n.value.args) == 1
             and isinstance(n.value.args[0], ast.Name) and n.value.args[0].id == "DATA"]
    if len(start) != 1:
        raise ValueError("payload展開境界が不明")
    body = tree.body[start[0] + 1:]
    return payload, body


def common_sources(payload):
    result = {}
    for key, prefix in (("HELPER_FILES", "helpers"), ("IMPLEMENTATION_FILES", "implementation")):
        for name, text in payload[key].items():
            shared_source._name(name)
            if not isinstance(text, str):
                raise ValueError("テキストソースのみ対応")
            result[f"{prefix}/{name}"] = text.encode()
    return result


def _sources_with_extras(payload, extra_sources):
    sources = common_sources(payload)
    for name, data in (extra_sources or {}).items():
        shared_source._name(name)
        if name in sources or not isinstance(data, bytes):
            raise ValueError("追加ソースの衝突/型が不正")
        sources[name] = data
    return sources


def make_bundle_from_notebook(notebook: dict, bundle_path: Path, *, extra_sources=None):
    payload, _ = payload_from_notebook(notebook)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        paths = {}
        for name, data in _sources_with_extras(payload, extra_sources).items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            paths[name] = path
        return shared_source.build_bundle(paths, bundle_path)


def convert_notebook(notebook: dict, reference: dict, *, input_bundle: str, scratch_directory: str, extra_sources=None):
    """実行せず4セルを生成。Input/全回収/予算/nativeゲートの解放はしない。"""
    import copy
    if len(notebook["cells"]) != 4 or any(c["cell_type"] != "code" for c in notebook["cells"]):
        raise ValueError("4codeセルのみ対応")
    payload, body = payload_from_notebook(notebook)
    if {n: shared_source.proof(v) for n, v in _sources_with_extras(payload, extra_sources).items()} != reference["files"]:
        raise ValueError("共通Inputと旧payloadのソース集合/bytesが不一致")
    scratch = Path(scratch_directory)
    output = Path("/kaggle/working")
    if not scratch.is_absolute() or ".." in scratch.parts or scratch == output or output in scratch.parents:
        raise ValueError("共通ソースはOutput外の絶対パスへ展開する")
    changes = dict(helpers=0, implementation=0, mkdir=0, loops=0, clock=0)
    modified = []
    for node in body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name == "STARTED":
                node.value = ast.Name(id="BOOTSTRAP_STARTED", ctx=ast.Load())
                changes["clock"] += 1
            if name in ("HELPERS", "IMP"):
                key = "helpers" if name == "HELPERS" else "implementation"
                node.value = ast.parse(f"SOURCE_ROOT / {key!r}", mode="eval").body
                changes[key] += 1
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == "HELPERS.mkdir":
            changes["mkdir"] += 1
            continue
        if isinstance(node, ast.For) and isinstance(node.iter, ast.Call) and ast.unparse(node.iter.func) in (
            "HELPER_FILES.items", "IMPLEMENTATION_FILES.items"
        ):
            changes["loops"] += 1
            continue
        modified.append(node)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == "OUT.mkdir":
            modified.extend(ast.parse(
                "shutil.copy2(SOURCE_RECEIPT, OUT/'source_reference.json')"
            ).body)
    if changes != dict(helpers=1, implementation=1, mkdir=1, loops=2, clock=1):
        raise ValueError("未対応の旧Notebook構造。推測変換しない")
    # 小さい検証loaderだけをbootstrapとして残す。全commonソースはInputに1回だけ保存。
    loader = Path(shared_source.__file__).read_text()
    small = {k: v for k, v in payload.items() if k not in ("HELPER_FILES", "IMPLEMENTATION_FILES")}
    packed = base64.b64encode(gzip.compress(json.dumps(small, ensure_ascii=False).encode(), mtime=0)).decode()
    header = (
        "import base64,gzip,json,shutil,time\nfrom pathlib import Path\nBOOTSTRAP_STARTED=time.monotonic()\n"
        f"DATA=json.loads(gzip.decompress(base64.b64decode({packed!r})))\nglobals().update(DATA)\n"
        f"SOURCE_REFERENCE={reference!r}\nSOURCE_ROOT=Path({str(scratch)!r})\n"
        "SOURCE_RECEIPT=SOURCE_ROOT.with_name(SOURCE_ROOT.name+'.reference.json')\n"
        "_loader={}\n" + f"exec(compile({loader!r},'shared_source_bootstrap','exec'),_loader)\n"
        + f"_loader['install_bundle'](Path({input_bundle!r}),SOURCE_REFERENCE,SOURCE_ROOT,SOURCE_RECEIPT)\n"
    )
    result = copy.deepcopy(notebook)
    result["cells"][0]["source"] = header + ast.unparse(ast.fix_missing_locations(ast.Module(body=modified, type_ignores=[]))) + "\n"
    for cell in result["cells"]:
        cell["execution_count"], cell["outputs"] = None, []
        source = cell["source"]
        ast.parse("".join(source) if isinstance(source, list) else source, feature_version=(3, 10))
    return result
