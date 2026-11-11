"""Byte-stable stored ZIP, shared by host packaging and Kaggle actual-ZIP gate."""
import io,zipfile,hashlib

def make(members):
    assert len(members) in (13,14)
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
        for name,data in sorted(members.items()):
            assert name and '/' not in name and '\\' not in name and name not in ('.','..')
            info=zipfile.ZipInfo(name,date_time=(2026,11,11,0,0,0));info.create_system=3
            info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED;z.writestr(info,data)
    data=output.getvalue();assert len(data)<64*1024**2
    with zipfile.ZipFile(io.BytesIO(data)) as z:assert z.testzip() is None
    return data
