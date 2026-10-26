"""固定13 memberとZIPヘッダからR0/D1実ZIPをbyte単位で再現。ML不要。"""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import zipfile


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def changed_policy(raw):
    import ast,copy
    tree=ast.parse(raw)
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='getUserPolicy')
    calls=[n for n in ast.walk(function) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='CpuPolicy']
    assert len(calls)==1 and len(calls[0].args)==5 and not calls[0].keywords
    assert isinstance(calls[0].args[-1],ast.Constant) and calls[0].args[-1].value is False
    needle=b'getActionDistributionClass, False)'
    assert raw.count(needle)==1
    result=raw.replace(needle,b'getActionDistributionClass, True)')
    calls[0].args[-1].value=True
    assert ast.dump(tree)==ast.dump(ast.parse(result))
    return result


def template(path):
    with zipfile.ZipFile(path) as archive:
        result=[]
        for item in archive.infolist():
            assert item.compress_type==zipfile.ZIP_STORED
            result.append(dict(name=item.filename,date=list(item.date_time),create_system=item.create_system,
                create_version=item.create_version,extract_version=item.extract_version,internal_attr=item.internal_attr,
                external_attr=item.external_attr,extra=base64.b64encode(item.extra).decode(),comment=base64.b64encode(item.comment).decode()))
        return dict(entries=result,comment=base64.b64encode(archive.comment).decode())


def write_zip(path,members,header):
    path=Path(path)
    if path.exists():raise ValueError('refuse existing ZIP overwrite')
    assert set(members)=={row['name'] for row in header['entries']} and len(members)==13
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_STORED) as archive:
        archive.comment=base64.b64decode(header['comment'])
        for row in header['entries']:
            assert Path(row['name']).name==row['name'] and '/' not in row['name']
            item=zipfile.ZipInfo(row['name'],tuple(row['date']));item.compress_type=zipfile.ZIP_STORED
            for key in ('create_system','create_version','extract_version','internal_attr','external_attr'):setattr(item,key,row[key])
            item.extra=base64.b64decode(row['extra']);item.comment=base64.b64decode(row['comment'])
            archive.writestr(item,members[row['name']])


def inspect_zip(path,expected):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None and len(archive.namelist())==len(set(archive.namelist()))==13
        assert {name:hashlib.sha256(archive.read(name)).hexdigest() for name in archive.namelist()}==expected
    return dict(zip_sha256=sha(path),zip_bytes=Path(path).stat().st_size,members_sha256=expected)


def prepare(base,output,plan,binding):
    """KaggleでC0参照と固定R0重みから再現し、比較は必ず実ZIP展開を使う。"""
    from projection import package
    source=Path(base)/'R0_source';package(Path(base)/'FinalL50',source,'R0',binding)
    members={p.name:p.read_bytes() for p in source.iterdir() if p.is_file()}
    assert {name:hashlib.sha256(raw).hexdigest() for name,raw in members.items()}==plan['variants']['F']
    source_zip=Path(base)/'F.zip';write_zip(source_zip,members,plan['zip_template'])
    assert sha(source_zip)==plan['source_zip_sha256']
    members['__init__.py']=changed_policy(members['__init__.py'])
    candidate=Path(output)/'D1.zip';write_zip(candidate,members,plan['zip_template'])
    assert sha(candidate)==plan['candidate_zip_sha256']
    return dict(F=inspect_zip(source_zip,plan['variants']['F']),D1=inspect_zip(candidate,plan['variants']['D1']))


def extract(path,target,expected):
    inspect_zip(path,expected);target=Path(target)
    if target.exists():raise ValueError('fresh package directory required')
    target.mkdir()
    with zipfile.ZipFile(path) as archive:
        for name in expected:(target/name).write_bytes(archive.read(name))


def materialize(base,work,card,binding,plan,candidate_zip):
    from projection import package
    base,work=Path(base),Path(work)
    focal=base/'F.zip' if card['variant']=='F' else Path(candidate_zip)
    extract(focal,work/'PoolFocal',plan['variants'][card['variant']])
    opponent=package(base/'FinalL50',work/'PoolOpponent',card['opponent'],binding) if card['opponent'] in ('C0','A25','B26') else None
    for name in ('src','Agents','H4','validate.py','common'):
        (work/name).symlink_to((base/name).resolve(),target_is_directory=(base/name).is_dir())
    result=dict(PoolFocal=plan['variants'][card['variant']])
    if opponent is not None:result['PoolOpponent']=opponent
    return result
