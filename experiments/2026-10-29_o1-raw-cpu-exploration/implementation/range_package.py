"""固定13 memberとZIPヘッダからR0/Rcap実ZIPをbyte単位で再現。ML不要。"""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import zipfile


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def changed_config(raw):
    value=json.loads(raw);assert value['shotThresholdTable']==[0.,.1,.2,.3,.4,.5]
    value['shotThresholdTable'][-1]=1.
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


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
    """全回収済み本学習の実ZIPをInputから検証して展開。重み再構築なし。"""
    hits=[p for p in Path('/kaggle/input').rglob('candidate_input_manifest.json') if sha(p)==plan['candidate_manifest_sha256']]
    if len(hits)!=1:raise ValueError('missing or ambiguous candidate publication')
    manifest=json.loads(hits[0].read_bytes())
    if manifest['status']!='verified_main_candidates':raise ValueError('unverified weights')
    result={}
    for arm in ('R0','Ctrain','O1_raw'):
        source=hits[0].parent/(arm+'.zip');pin=manifest['arms'][arm]
        if sha(source)!=pin['zip_sha256'] or source.stat().st_size!=pin['zip_bytes'] or not source.stat().st_size<64000000:raise ValueError('candidate ZIP identity/size')
        result[arm]=inspect_zip(source,plan['variants'][arm])
        target=Path(base)/(arm+'.zip')
        if target.exists():
            if sha(target)!=sha(source):raise ValueError('existing ZIP differs')
        else:shutil.copyfile(source,target)
    return result


def extract(path,target,expected):
    inspect_zip(path,expected);target=Path(target)
    if target.exists():raise ValueError('fresh package directory required')
    target.mkdir()
    with zipfile.ZipFile(path) as archive:
        for name in expected:(target/name).write_bytes(archive.read(name))


def materialize(base,work,card,binding,plan,candidate_zip):
    from projection import package
    base,work=Path(base),Path(work)
    focal=base/(card['variant']+'.zip')
    extract(focal,work/'PoolFocal',plan['variants'][card['variant']])
    opponent=package(base/'FinalL50',work/'PoolOpponent',card['opponent'],binding) if card['opponent'] in ('C0','A25','B26') else None
    for name in ('src','Agents','H4','validate.py','common'):
        (work/name).symlink_to((base/name).resolve(),target_is_directory=(base/name).is_dir())
    result=dict(PoolFocal=plan['variants'][card['variant']])
    if opponent is not None:result['PoolOpponent']=opponent
    return result
