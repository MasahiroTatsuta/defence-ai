"""完了済み同一原票をmacOSのCOW cloneへ置き換える。bytes/パス/個別属性は維持。

ハードリンクや圧縮形式変更は使わない。clone失敗を通常copyへfallbackして削減扱いしない。
論理bytesは変わらないので、これだけを理由に5GiBの論理予算をGOへ変えない。
"""
import ctypes
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import stat
import sys


class _AttrList(ctypes.Structure):
    _fields_ = [("bitmapcount", ctypes.c_ushort), ("reserved", ctypes.c_ushort),
                ("common", ctypes.c_uint32), ("volume", ctypes.c_uint32),
                ("directory", ctypes.c_uint32), ("file", ctypes.c_uint32), ("fork", ctypes.c_uint32)]


class _Timespec(ctypes.Structure):
    _fields_ = [("seconds", ctypes.c_long), ("nanoseconds", ctypes.c_long)]


class _BirthResult(ctypes.Structure):
    _pack_ = 4
    _fields_ = [("length", ctypes.c_uint32), ("birth", _Timespec)]


def _birthtime(path):
    attrs, result = _AttrList(5, 0, 0x200, 0, 0, 0, 0), _BirthResult()  # ATTR_CMN_CRTIME
    if _native().getattrlist(os.fsencode(path), ctypes.byref(attrs), ctypes.byref(result), ctypes.sizeof(result), 0):
        raise OSError(ctypes.get_errno(), "get creation time failed")
    return result.birth.seconds, result.birth.nanoseconds


def _set_birthtime(path, value):
    attrs, timestamp = _AttrList(5, 0, 0x200, 0, 0, 0, 0), _Timespec(*value)
    if _native().setattrlist(os.fsencode(path), ctypes.byref(attrs), ctypes.byref(timestamp), ctypes.sizeof(timestamp), 0):
        raise OSError(ctypes.get_errno(), "set creation time failed")


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024**2), b""):
            h.update(block)
    return h.hexdigest()


def attributes(path):
    s = Path(path).stat()
    return dict(mode=stat.S_IMODE(s.st_mode), uid=s.st_uid, gid=s.st_gid, mtime_ns=s.st_mtime_ns,
                birthtime=_birthtime(path), flags=getattr(s, "st_flags", 0),
                xattrs=_xattrs(path))


@lru_cache(maxsize=1)
def _native():
    if sys.platform != "darwin":
        raise RuntimeError("この保存最適化はmacOS clonefile専用")
    lib = ctypes.CDLL(None, use_errno=True)
    lib.clonefile.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32)
    lib.clonefile.restype = ctypes.c_int
    lib.copyfile.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_uint32)
    lib.copyfile.restype = ctypes.c_int
    lib.listxattr.argtypes = (ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
    lib.listxattr.restype = ctypes.c_ssize_t
    lib.getxattr.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t,
                            ctypes.c_uint32, ctypes.c_int)
    lib.getxattr.restype = ctypes.c_ssize_t
    lib.setxattr.argtypes = lib.getxattr.argtypes
    lib.setxattr.restype = ctypes.c_int
    for name in ("getattrlist", "setattrlist"):
        fn = getattr(lib, name)
        fn.argtypes = (ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong)
        fn.restype = ctypes.c_int
    return lib


def _xattrs(path):
    lib, name = _native(), os.fsencode(path)
    size = lib.listxattr(name, None, 0, 0)
    if size < 0:
        raise OSError(ctypes.get_errno(), "listxattr failed")
    if not size:
        return {}
    buf = ctypes.create_string_buffer(size)
    used = lib.listxattr(name, buf, size, 0)
    if used < 0:
        raise OSError(ctypes.get_errno(), "listxattr changed")
    result = {}
    for key in buf.raw[:used].split(b"\0"):
        if not key:
            continue
        size = lib.getxattr(name, key, None, 0, 0, 0)
        if size < 0:
            raise OSError(ctypes.get_errno(), "getxattr failed")
        value = ctypes.create_string_buffer(size)
        got = lib.getxattr(name, key, value, size, 0, 0)
        if got < 0:
            raise OSError(ctypes.get_errno(), "getxattr changed")
        result[key] = value.raw[:got]
    return result


def clone_identical(source, target, expected_sha, *, native=None, prepared_directory=None):
    """照合済みの新cloneを原子的に設置する。失敗時は元targetと準備ファイルを保持。

    copyfile(flags=7=ACL|STAT|XATTR)はtargetの属性だけをcloneへコピーする。
    DATA flagは渡さず、sourceとのCOWデータ共有を保持する。
    """
    source, target = Path(source), Path(target)
    if prepared_directory is None:
        temporary = target.with_name(target.name + ".cow-prepared")
    else:
        directory = Path(prepared_directory)
        directory.mkdir(parents=True, exist_ok=True)
        temporary = directory / (hashlib.sha256(os.fsencode(target.resolve())).hexdigest() + ".cow")
    if source.is_symlink() or target.is_symlink() or not source.is_file() or not target.is_file():
        raise ValueError("通常ファイルだけを対象にする")
    src_stat, dst_stat = source.stat(), target.stat()
    if (source.resolve() == target.resolve() or src_stat.st_dev != dst_stat.st_dev
            or temporary.parent.stat().st_dev != dst_stat.st_dev):
        raise ValueError("同一ファイル/異なるfilesystemは対象外")
    if temporary.exists() or temporary.is_symlink():
        raise ValueError("前回の準備原本が残っている")
    if src_stat.st_size != dst_stat.st_size or sha(source) != expected_sha or sha(target) != expected_sha:
        raise ValueError("COW前のサイズ/SHA不一致")
    before = attributes(target)
    if before["flags"]:
        raise ValueError("flags付きファイルは自動最適化しない")
    lib = _native() if native is None else native
    if lib.clonefile(os.fsencode(source), os.fsencode(temporary), 1) != 0:  # CLONE_NOFOLLOW
        raise OSError(ctypes.get_errno(), "clonefile failed; original retained")
    if lib.copyfile(os.fsencode(target), os.fsencode(temporary), None, 7) != 0:  # COPYFILE_METADATA
        raise OSError(ctypes.get_errno(), "metadata copy failed; original retained")
    # COPYFILE_STATだけでは、古いsourceの作成日時を新しいtarget日時へ戻せない場合がある。
    _set_birthtime(temporary, before["birthtime"])
    if sha(temporary) != expected_sha or attributes(temporary) != before:
        raise ValueError("clone後のbytes/属性が不一致。元原票は保持")
    now = target.stat()
    if now.st_ino != dst_stat.st_ino or now.st_mtime_ns != dst_stat.st_mtime_ns or sha(target) != expected_sha:
        raise ValueError("準備中に元原票が変化")
    os.replace(temporary, target)
    if sha(target) != expected_sha or attributes(target) != before:
        raise RuntimeError("設置後の整合性検査失敗")
    return dict(status="byte_and_attributes_preserved_cow_clone", bytes=dst_stat.st_size,
                sha256=expected_sha, inode_changed=target.stat().st_ino != dst_stat.st_ino,
                independent_inode=target.stat().st_ino != source.stat().st_ino,
                logical_bytes_saved=0, ctime_and_inode_preserved=False)
