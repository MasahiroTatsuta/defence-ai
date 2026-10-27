"""共通ソースを1個のInput ZIPへ束ね、OutputにはSHA参照だけを残す。

過去原本の削除/置換はしない。検証・展開はモデルを起動する前に行う。
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

SCHEMA = "shared-source-input-v1"
MAX_FILES = 1024
MAX_MEMBER_BYTES = 16 * 1024**2
MAX_TOTAL_BYTES = 64 * 1024**2
MANIFEST = "source_manifest.json"


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode()


def proof(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def _name(name):
    p = PurePosixPath(name)
    if (not isinstance(name, str) or not name or not p.parts or "\\" in name or "\x00" in name or p.is_absolute()
            or ".." in p.parts or "." in p.parts or p.as_posix() != name):
        raise ValueError("非正規または範囲外のソース名")
    return name


def _json(data):
    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("JSONキー重複")
            result[key] = value
        return result
    return json.loads(data, object_pairs_hook=unique)


def build_bundle(sources: dict, destination: Path) -> dict:
    """明示したファイルだけを決定的ZIPへ保存する。symlink/上書きは拒否。"""
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise ValueError("bundle既存: 旧版を保持してください")
    if not 0 < len(sources) <= MAX_FILES:
        raise ValueError("ソース件数の上限")
    contents = {}
    for name, path in sorted(sources.items()):
        _name(name)
        if name == MANIFEST:
            raise ValueError("予約済みmanifest名")
        path = Path(path)
        if path.is_symlink() or not path.is_file():
            raise ValueError("通常ファイルだけを束ねる")
        if path.stat().st_size > MAX_MEMBER_BYTES:
            raise ValueError("単一ソースの上限")
        contents[name] = path.read_bytes()
    if sum(map(len, contents.values())) > MAX_TOTAL_BYTES:
        raise ValueError("ソース合計の上限")
    manifest = dict(schema=SCHEMA, files={n: proof(v) for n, v in contents.items()})
    manifest_bytes = encoded(manifest)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "x", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted({**contents, MANIFEST: manifest_bytes}.items()):
            info = ZipInfo(name, date_time=(2026, 10, 27, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100444 << 16
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, data, compresslevel=9)
    reference = dict(schema=SCHEMA, archive=proof(destination.read_bytes()),
                     manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(), files=manifest["files"])
    verify_bundle(destination, reference)
    return reference


def verify_bundle(path: Path, reference: dict) -> dict:
    """archiveと全memberを検査。欠損/余分/重複/リンク/ZIP traversalを拒否。"""
    path = Path(path)
    if reference["schema"] != SCHEMA or path.stat().st_size > MAX_TOTAL_BYTES + 1024**2:
        raise ValueError("bundle schema/容量が不正")
    if proof(path.read_bytes()) != reference["archive"]:
        raise ValueError("bundle SHA/bytes不一致")
    with ZipFile(path) as archive:
        entries = archive.infolist()
        names = [entry.filename for entry in entries]
        if len(names) != len(set(names)) or not 1 < len(names) <= MAX_FILES + 1:
            raise ValueError("ZIP member件数/重複が不正")
        for entry in entries:
            _name(entry.filename)
            mode = (entry.external_attr >> 16) & 0o170000
            if mode != stat.S_IFREG or entry.file_size > MAX_MEMBER_BYTES:
                raise ValueError("ZIP member種別/サイズが不正")
        if sum(e.file_size for e in entries) > MAX_TOTAL_BYTES + 1024**2:
            raise ValueError("展開容量の上限")
        raw_manifest = archive.read(MANIFEST)
        if hashlib.sha256(raw_manifest).hexdigest() != reference["manifest_sha256"]:
            raise ValueError("manifest SHA不一致")
        manifest = _json(raw_manifest)
        if (manifest["schema"] != SCHEMA or manifest["files"] != reference["files"]
                or set(names) != set(manifest["files"]) | {MANIFEST}):
            raise ValueError("ソース集合が不一致")
        # ファイルとその親ファイルが同居するZIPも拒否する。
        for name in manifest["files"]:
            if any(p.as_posix() in manifest["files"] for p in PurePosixPath(name).parents if p.as_posix() != "."):
                raise ValueError("ソース名が親ファイルと衝突")
            if proof(archive.read(name)) != manifest["files"][name]:
                raise ValueError("ソースmember SHA/bytes不一致")
    return manifest


def install_bundle(path: Path, reference: dict, destination: Path, receipt_path: Path) -> dict:
    """検査後だけ新しい/tmp等へ展開し、Outputへ参照票を保存する。

    失敗時の.partialは消さず保持する。Outputへソース本体を再コピーしない。
    receiptとInput bundleが揃えば、後日同一bytesの全ソースを再展開できる。
    """
    path, destination, receipt_path = map(Path, (path, destination, receipt_path))
    manifest = verify_bundle(path, reference)
    temporary = destination.with_name(destination.name + ".partial")
    if any(p.exists() or p.is_symlink() for p in (destination, temporary, receipt_path)):
        raise ValueError("展開先/参照票の既存原本への上書き禁止")
    temporary.mkdir(parents=True)
    with ZipFile(path) as archive:
        for name, expected in manifest["files"].items():
            target = temporary / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(archive.read(name))
            if proof(target.read_bytes()) != expected:
                raise ValueError("展開後SHA不一致")
            target.chmod(0o444)
    temporary.rename(destination)
    receipt = dict(schema=SCHEMA, status="all_members_verified", reference=reference,
                   installed_directory=str(destination), source_output_copies=0)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    with receipt_path.open("xb") as stream:
        stream.write(encoded(receipt))
    return receipt


def verify_reference(receipt_path: Path, bundle_path: Path) -> dict:
    receipt = _json(Path(receipt_path).read_bytes())
    if (receipt["schema"] != SCHEMA or receipt["status"] != "all_members_verified"
            or receipt["source_output_copies"] != 0):
        raise ValueError("Input参照票が未完了または不正")
    verify_bundle(bundle_path, receipt["reference"])
    return receipt
