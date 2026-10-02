"""Launch state-machine fixtures; never connect to Kaggle."""
import contextlib
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

import api_launch
import api_preflight

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(path):
    return json.loads(path.read_text())


def reject(fn):
    try:fn()
    except (AssertionError,FileExistsError):return
    raise AssertionError('duplicate/stale launch accepted')


def main():
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)
        local=root/'experiment';dest=local/'api_launch';dest.mkdir(parents=True)
        notebooks=root/'kaggle_nb/notebooks';notebooks.mkdir(parents=True)
        shutil.copyfile(ROOT/'kaggle_nb/notebooks/cpu_target_fallback_diagnostic.ipynb',notebooks/'cpu_target_fallback_diagnostic.ipynb')
        for n in ('manifest.json','verification.json'):shutil.copyfile(HERE/n,local/n)
        pref=read(HERE/'api_launch/latest_preflight.json')
        pref['checked_at']=datetime.now(timezone.utc).isoformat()
        (dest/'latest_preflight.json').write_text(json.dumps(pref))
        calls=[]
        def preflight_get(url,tok):
            assert tok=='fixture-token'
            if 'kernels/pull?' in url:
                if 'defence-ai14' in url:
                    import urllib.error
                    raise urllib.error.HTTPError(url,403,'Forbidden',{},io.BytesIO(b'{"code":403,"message":"Permission denied"}'))
                version=2 if 'defence-ai4' in url else 1
                return dict(metadata=dict(currentVersionNumber=version))
            if 'kernels/status?' in url:return dict(status='complete')
            if 'page=1' in url:
                return [dict(ref='masahirotatsuta/'+s) for s in ('defence-ai4','defence-ai11','defence-ai13')]
            return []
        with patch.object(api_preflight,'HERE',local),patch.object(api_preflight,'ROOT',root), \
                patch.object(api_preflight,'get',preflight_get),patch.object(api_preflight,'token',lambda:'fixture-token'), \
                contextlib.redirect_stdout(io.StringIO()):
            assert api_preflight.main()==0
        pref=read(dest/'latest_preflight.json')
        assert pref['status']=='ready_to_launch' and pref['target_absent'] and pref['own_kernel_count']==3
        pref['checked_at']=datetime.now(timezone.utc).isoformat()
        (dest/'latest_preflight.json').write_text(json.dumps(pref))
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self):return json.dumps(dict(versionNumber=1,kernelId=123,error='',url='https://www.kaggle.com/code/masahirotatsuta/defence-ai14')).encode()
        def post(request):
            assert request.method=='POST' and request.full_url.endswith('/kernels/push')
            data=json.loads(request.data);calls.append(data)
            assert data['id']==0 and data['isPrivate'] and not data['enableInternet'] and not data['enableGpu']
            assert data['sessionTimeoutSeconds']==10800
            assert all(isinstance(c['source'],str) for c in json.loads(data['text'])['cells'])
            return Response()
        def get(url,tok):
            if 'pull?' in url:
                req=calls[-1]
                return dict(metadata=dict(id=123,currentVersionNumber=1,**{k:v for k,v in req.items()
                    if k in ('isPrivate','enableGpu','enableTpu','enableInternet','kernelType','language',
                        'datasetDataSources','competitionDataSources','modelDataSources','kernelDataSources')}),blob=dict(source=req['text']))
            return dict(status='running')
        with patch.object(api_launch,'HERE',local),patch.object(api_launch,'ROOT',root), \
                patch.object(api_launch,'get',get),patch.object(api_launch,'token',lambda:'fixture-token'), \
                patch('urllib.request.urlopen',post),patch.object(sys,'argv',['api_launch.py','--launch']), \
                contextlib.redirect_stdout(io.StringIO()):
            api_launch.main()
            report=read(dest/'launch_report.json')
            assert report['status']=='saved_version_verified' and report['session_status']=='running'
            reject(api_launch.main)
            assert len(calls)==1
    result=dict(status='passed',actual_kaggle_post=False,tests=[
        '403 direct pull requires complete authenticated own listing before absence accepted',
        'request CPU/Private/Internet Off/3h and string notebook sources',
        'single POST, saved version/settings/inputs/code-cell hashes checked',
        'second launch rejected by persistent lock; no duplicate POST'])
    (HERE/'api_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
