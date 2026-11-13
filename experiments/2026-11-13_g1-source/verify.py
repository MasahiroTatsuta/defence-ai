"""Host stdlibによる全原票・実4セル・native bytes・契約票の独立照合。"""
import hashlib,zipfile
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from recover import codes
from bootstrap_control import total


def verify(attempt):
 arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json');job=read(attempt/'job.json');spec=read(attempt/'spec.json');source=read(HERE/'source_manifest.json')
 assert set(inventory)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p.name!='inventory.json'}
 for n,pin in inventory.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
 assert {n[6:] for n in inventory if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(arc/'output-list.json')}
 meta=read(arc/'metadata.json');assert read(arc/'status.json')['status']=='complete'
 assert meta['isPrivate'] and meta['currentVersionNumber']==1 and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
 assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
 assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
 invs=list((arc/'files').rglob('evidence_inventory.json'));assert len(invs)==1;out=invs[0].parent;proof=read(invs[0])
 assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
 for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
 assert read(out/'summary.json')['status']=='complete_pending_api_recovery'
 env=read(out/'environment.json');assert env['distribution_version']=='1.2.0'
 assert {n:v['sha256'] for n,v in env['installed_wheels'].items()}==source['base']['spec']['distribution']['wheels']
 assert sha(out/'g1_source.zip')==source['sha256'] and read(out/'g1_source_manifest.json')==source
 with zipfile.ZipFile(out/'g1_source.zip') as z:
  assert len(z.namelist())==len(source['members']) and z.testzip() is None
  assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==source['members']
 contract=read(out/'contract/contract.json');assert contract['status']=='passed' and contract['state_tensors']==315 and contract['Source_SHA256']==source['sha256']
 assert contract['model_sha256']==source['spec']['candidate']['members_sha256']['model.pth'] and contract['candidate_SHA256']==source['spec']['candidate']['sha256']
 assert contract['exact_saved_inputs_actions_logits_hidden_rng'] and contract['native_live_matches']==0
 native=read(out/'contract/native_math.json');assert native['status']=='passed' and native['native_full_deploy_cases']==528 and native['native_friend_order_color_cases']==48
 replay=read(out/'contract/NN_replay.json');assert replay['status']=='passed' and replay['exact_policy_actions_NN_hidden_RNG'] and replay['input_sha256']==source['spec']['fixture']['sha256']
 assert len(replay['proofs'])==2 and all(x['calls']==128 for x in replay['proofs']) and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
 assert total(attempt)<=job['all_raw_cap_bytes'] and total(HERE)<read(HERE/'budget.json')['new_reserved_bytes']
 return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
  inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),
  source_SHA256=source['sha256'],candidate_SHA256=source['spec']['candidate']['sha256'],output_root=str(out),
  native_full_deploy_contract_cases=528,native_friend_order_color_cases=48,exact_policy_replay_calls_each=128,strict_replay_modes=2,
  native_live_matches=0,performance_samples_added=0)
