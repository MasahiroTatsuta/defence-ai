"""494/495の現在のAPI状態を再照会し、存在しないslugと比較する。

No runsは照会時点の事実として記録し、終端・全回収へ変換しない。
"""
import json,sys,urllib.error,urllib.parse,urllib.request
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=H.parent/'2026-11-02_pmix-live-backend'
sys.path.insert(0,str(LIVE));from common import verified_tls,sha
from transport import API,gate,token

def probe(slug,endpoint,credential):
 keys={'user_name':'masahirotatsuta','kernel_slug':slug} if endpoint=='output' else {'userName':'masahirotatsuta','kernelSlug':slug}
 request=urllib.request.Request(API+'/kernels/'+endpoint+'?'+urllib.parse.urlencode(keys),headers={'Authorization':'Bearer '+credential})
 gate()
 try:
  with urllib.request.urlopen(request,timeout=45) as response:
   result=json.loads(response.read())
   return {'http_code':response.status,'status':result.get('status'),'file_count':len(result.get('files') or []) if endpoint=='output' else None}
 except urllib.error.HTTPError as exc:
  try:body=json.loads(exc.read(16384));message=body.get('message','')
  except (ValueError,UnicodeError):message=''
  allowed={'No runs found for this kernel.',"Permission 'kernelSessions.get' was denied","Permission 'kernels.get' was denied"}
  return {'http_code':exc.code,'message':message if message in allowed else 'other_or_unavailable'}

def main():
 verified_tls();credential=token();rows={}
 for slug in ('defence-ai494','defence-ai495','defence-ai99999999'):
  rows[slug]={name:probe(slug,name,credential) for name in ('status','pull','output')}
 pins={}
 for slug in ('defence-ai494','defence-ai495'):
  job=LIVE/('runs/source_'+slug)/'job01'
  pins[slug]={name:sha(job/name) for name in ('post_once.lock','execution.json','post.json','acceptance_unknown.json')}
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 out=H/('empty_runs_observation_'+stamp+'.json')
 data={'observed_utc':datetime.now(timezone.utc).isoformat(),'api_results':rows,'post_original_sha256':pins,'user_report':'No matching or unnamed notebook visible in Kaggle Code list','interpretation':'Only the current API responses are established; neither no future run nor full recovery is proved.','terminal_or_recovered':False}
 with out.open('x') as f:json.dump(data,f,indent=2);f.write('\n')
 print(json.dumps({'file':str(out),'api_results':rows,'terminal_or_recovered':False},ensure_ascii=False))
if __name__=='__main__':main()
