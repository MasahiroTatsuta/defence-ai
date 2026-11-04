"""失敗済みretryも独立回収済みなら既知seedとして検査し、改変は拒否。"""
import json,tempfile
from pathlib import Path
import reserve_seed as s
with tempfile.TemporaryDirectory() as d:
 a=Path(d)/'attempt';job=a/'job01';job.mkdir(parents=True);e=job/'execution.json';req=job/'request.json';inv=job/'recovered/inventory.json';inv.parent.mkdir()
 e.write_text('{}');req.write_text('{}');inv.write_text('{}');(a/'watch_state.json').write_text(json.dumps({'remote_status':'error','all_api_recovered':True}))
 proof={'execution_sha256':s.sha(e),'request_sha256':s.sha(req),'inventory_sha256':s.sha(inv),'remote_status':'error'};s.verify_prior_gpu(e,proof)
 req.write_text('{"changed":true}')
 try:s.verify_prior_gpu(e,proof);raise AssertionError('altered prior request accepted')
 except s.ReservationError:pass
print('seed audit: recovered failed GPU attempt accepted only with unchanged settled originals')
