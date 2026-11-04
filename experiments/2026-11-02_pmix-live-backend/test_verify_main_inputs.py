"""実4群の保存票を模擬API経由で再照合し、欠損・改変を拒否する。"""
import io
from common import HERE,ROOT,read
import verify_main_inputs as v
src=ROOT/'experiments/2026-11-02_pmix-gpu2-release';binding=read(src/'main_input_binding.json');gate=read(src/'all_routes_gate.json')
payload={};listing={}
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*args):self.close()
for role,pin in binding['roles'].items():
 a=HERE/'runs'/gate['selected_attempt_by_role'][role];native,=list((a/'job01/recovered/files').rglob('native_verification.json'));rows=[]
 for name in ('native_verification.json','source_receipt.json'):
  url='https://example.invalid/'+role+'/'+name;payload[url]=(native.parent/name).read_bytes();rows.append({'fileName':'run/'+name,'url':url})
 listing[pin['kernel_ref'].split('/')[1]]=rows
v.fetch_files=lambda owner,slug,credential:(listing[slug],None)
v.urllib.request.urlopen=lambda url,**kwargs:Response(payload[url])
assert v.verify(binding,'synthetic-only')['status']=='all_route_inputs_bound'
url=next(iter(payload));original=payload[url];payload[url]=b'{}'
try:v.verify(binding,'synthetic-only');raise AssertionError('tampered API report accepted')
except ValueError:pass
payload[url]=original;slug=next(iter(listing));listing[slug].append(listing[slug][0])
try:v.verify(binding,'synthetic-only');raise AssertionError('ambiguous report accepted')
except ValueError:pass
print('main Input verification: four actual saved native/Source receipts pass mock transfer; tamper and duplicate rejected')
