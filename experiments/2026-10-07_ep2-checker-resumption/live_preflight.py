"""GET-only full owned-list and immutable Input/source checks before launch."""
import json
import os
import socket
import urllib.parse
from campaign_common import *
from remote import require_saved,preflight,token,get,API,query,settings,stamp,OWNER


def main():
    import certifi
    os.environ['SSL_CERT_FILE']=certifi.where();socket.setdefaulttimeout(30)
    require_saved();p=plan();tok=token();dest=HERE/'source_status';checks={}
    first=preflight(p['jobs'][0],tok)
    owned=[]
    for page in range(1,21):
        rows=get(API+'/kernels/list?'+urllib.parse.urlencode(dict(group='profile',user=OWNER,page=page,pageSize=100)),tok)
        assert isinstance(rows,list);save(dest/f'own-list-{page}.json',rows)
        if not rows:break
        owned.extend(rows)
    else:raise RuntimeError('incomplete owned listing')
    refs={r['ref'] for r in owned}
    assert all(r.startswith(OWNER+'/') for r in refs)
    assert {OWNER+'/defence-ai4',OWNER+'/defence-ai11',OWNER+'/defence-ai195'}<=refs
    assert not {OWNER+'/'+j['slug'] for j in p['jobs']} & refs
    previous=read(TEMPLATE/'campaign.json')
    for slug,version in [('defence-ai4',2),('defence-ai11',1)]+[(f'defence-ai{i}',1) for i in range(173,177)]:
        pulled=get(API+'/kernels/pull?'+query(slug),tok);meta=pulled['metadata']
        status=get(API+'/kernels/status?'+query(slug),tok)
        assert meta['currentVersionNumber']==version and status['status']=='complete'
        source=json.loads(pulled['blob']['source']);hashes=code_hashes(source)
        assert hashes
        save(dest/(slug+'-metadata.json'),meta);save(dest/(slug+'-status.json'),status)
        save(dest/(slug+'-code-hashes.json'),hashes)
        if slug not in ('defence-ai4','defence-ai11'):
            job=next(j for j in previous['jobs'] if j['slug']==slug)
            settings(meta,job)
            assert hashes==code_hashes(read(ROOT/job['notebook']))
            assert meta['dockerImage']==p['docker_image']
            assert meta['id']==read(TEMPLATE/job['name']/'launch/launch_report.json')['kernel_id']
        checks[slug]=dict(version=version,status=status['status'],kernel_id=meta['id'],code_cell_sha256=hashes,
            saved_anchor_code_settings_image_equal=slug not in ('defence-ai4','defence-ai11'))
    save(dest/'preflight_summary.json',dict(status='passed',checked_at=stamp(),campaign_id=p['campaign_id'],
        first_preflight=first['status'],all30_slugs_absent=True,source_checks=checks,POST_attempted=False))
    print('開始前GET照合合格: 196..225全30名不存在、Input4 v2・11/173..176 v1 complete、参照コード/image/設定一致。',flush=True)


if __name__=='__main__':main()
