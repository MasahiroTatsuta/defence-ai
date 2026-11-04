"""Kaggleの現在の保存版・終端状態を認証付きGETで照会。POSTしない。"""
import re,sys,urllib.parse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-live-backend'))
from common import OWNER,verified_tls
from transport import API,get,token

def fetch(ref):
 if not isinstance(ref,str) or not re.fullmatch(re.escape(OWNER)+r'/[A-Za-z0-9_-]+',ref):raise ValueError('unexpected kernel owner/reference')
 slug=ref.split('/')[1];q=urllib.parse.urlencode({'userName':OWNER,'kernelSlug':slug});verified_tls();credential=token()
 pulled=get(API+'/kernels/pull?'+q,credential);state=get(API+'/kernels/status?'+q,credential)
 return {'metadata':pulled['metadata'],'status':state['status']}

if __name__=='__main__':raise RuntimeError('use only during authorized all-output audit')
