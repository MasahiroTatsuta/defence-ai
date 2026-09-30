"""defence-ai10保存版1の診断28試行を原本から照合して保管する。stdlibのみ。"""
import ast
from collections import defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUN='cpu_startup_20260929T164918Z_657077'


def read(path):return json.loads(Path(path).read_text())
def digest(data):return hashlib.sha256(data).hexdigest()
def sha(path):return digest(Path(path).read_bytes())
def codes(path):return [''.join(c['source']) for c in read(path)['cells'] if c['cell_type']=='code']
def encode(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def verify(source):
    raw=source/'files'/RUN
    meta=read(source/'kernel-metadata.json')
    assert meta['ref']=='masahirotatsuta/defence-ai10' and meta['currentVersionNumber']==1
    assert meta['enableGpu'] is False and meta['enableInternet'] is False
    notebook=codes(source/'defence-ai10.ipynb')
    assert notebook==codes(ROOT/'kaggle_nb/notebooks/cpu_startup_diagnostics.ipynb')
    constants={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(notebook[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','DIAG_SPEC')}
    base,comp,diag=(constants[k] for k in ('SPEC','COMP_SPEC','DIAG_SPEC'))
    assert comp==read(raw/'comparison_spec.json')
    assert diag==read(raw/'diagnostic_spec.json')==read(HERE/'manifest.json')
    for name,h in comp['helper_sha256'].items():assert sha(raw/'helpers'/name)==h,name
    for name,h in base['base_files'].items():assert sha(raw/'payload'/name)==h,name
    assert sha(raw/base['zip_name'])==base['zip_sha256']
    for m in comp['weight_manifest']['candidates'].values():assert sha(raw/'weights_input'/m['file'])==m['sha256']
    summary=read(raw/'summary.json');analysis=read(raw/'startup_analysis.json')
    assert summary['status']==analysis['status']=='startup_diagnostics_complete_pending_recovery'
    assert summary['diagnostic_status']=='complete' and summary['active_trial'] is None
    assert summary['full_matches']==analysis['full_matches']==0 and summary['matches']==[]
    assert analysis['auto_adopt'] is False and len(summary['trials'])==analysis['completed_trials']==28
    assert summary['environment']==read(raw/'environment.json')
    assert summary['environment']['versions']['torch']=='2.7.0+cpu'
    expected_trials=[];groups=defaultdict(list); reference_count=0; rows=[]
    for entry,row in zip(diag['schedule'],summary['trials']):
        weight,color,seed,repeat,mode=entry
        name=f'{weight}_{color}_{seed}_{repeat}_{mode}';expected_trials.append(name)
        p=raw/'trials'/name;trial=read(p/'first_action.json');reference=diag['reference'][f'{weight}_{color}_{seed}']
        assert row==dict(trial,weight=weight,repeat=repeat,directory='trials/'+name,
            reference_action_checked=reference['actions'] is not None)
        assert trial['status']=='first_action_completed' and trial['action_failures']==[]
        assert (trial['mode'],trial['seed'],trial['color'])==(mode,seed,color)
        assert trial['model_unloaded_before_action'] is True and trial['includes_first_model_load'] is True
        assert trial['full_match'] is False and 0<len(trial['cpu_affinity'])<=4
        assert 0<trial['peak_rss_bytes']<7.5*1024**3 and 0<trial['peak_traced_bytes']<7.5*1024**3
        assert len(trial['team_action_seconds'][color])==len(trial['team_action_cpu_seconds'][color])==1
        assert 0<trial['team_action_seconds'][color][0]<3.0
        for values in (trial['team_action_seconds'],trial['team_action_cpu_seconds']):
            assert all(math.isfinite(v) and v>=0 for seq in values.values() for v in seq)
        for key in ('agent_install_seconds','elapsed_seconds','process_import_seconds'):
            assert math.isfinite(trial[key]) and trial[key]>0
        for dependency in ('sympy','torch.fx.experimental.symbolic_shapes'):
            assert trial['modules_before_agent_import'][dependency] is False
            assert trial['modules_after_agent_import'][dependency]==(mode=='eager_dependency')
            assert trial['modules_before_action'][dependency]==(mode=='eager_dependency')
            assert trial['modules_after_action'][dependency] is True
        assert len(trial['actions'])==4 and all(k.startswith(color+'_') for k in trial['actions'])
        if reference['actions'] is not None:
            assert trial['actions']==reference['actions'];reference_count+=1
        groups[(weight,color,seed)].append(trial['actions'])
        assert sha(p/'rng_initial.json')==reference['rng_sha256']
        trace=read(p/'trace_manifest.json');data=gzip.decompress((p/'trace.jsonl.gz').read_bytes())
        assert digest(data)==trace['trace_sha256'] and len(data)==trace['uncompressed_bytes']
        frames=[json.loads(line) for line in data.splitlines()]
        assert len(frames)==trace['frames']==1 and trace['steps']==0 and trace['completed'] is False
        assert digest(encode(frames[0]['state']))==trace['initial_state_sha256']==reference['initial_state_sha256']
        config=read(p/'initial_config.json')
        assert digest(encode({k:config[k] for k in ('manager','factory')}))==trace['config_sha256']==reference['config_sha256']
        decisions=read(p/'decision_manifest.json');data=gzip.decompress((p/'decisions.jsonl.gz').read_bytes())
        assert digest(data)==decisions['sha256'] and len(data)==decisions['uncompressed_bytes']==0
        assert decisions['completed'] is False and decisions['policy_calls']==4 and decisions['changed_actions']==0
        expected=dict(base['agent_files'],**{'__init__.py':diag['agent_sha256'][mode],
            'model.pth':comp['weight_manifest']['candidates'][weight]['sha256'],
            'checkpoint.json':digest(comp['checkpoint_text'][weight].encode())})
        assert read(p/'agent_manifest.json')==expected
        rows.append(row)
    assert sorted(expected_trials)==sorted(p.name for p in (raw/'trials').iterdir() if p.is_dir())
    assert reference_count==24 and len(groups)==7 and all(len(v)==4 and all(a==v[0] for a in v) for v in groups.values())
    for name,h in expected.items():assert sha(raw/'payload/eval/SubmissionAgent'/name)==h,name
    modes={}
    for mode in ('original','eager_dependency'):
        selected=[r for r in rows if r['mode']==mode]
        action=[r['team_action_seconds'][r['color']][0] for r in selected]
        installs=[r['agent_install_seconds'] for r in selected]
        assert analysis['modes'][mode]==dict(trials=14,first_action_completed=14,timeouts=0,
            action_seconds=action,agent_install_seconds=installs)
        modes[mode]=dict(trials=14,timeouts=0,action_min_seconds=min(action),action_max_seconds=max(action),
            action_mean_seconds=statistics.mean(action),action_se_seconds=statistics.stdev(action)/math.sqrt(14),
            initialization_mean_seconds=statistics.mean(installs),
            peak_rss_bytes=max(r['peak_rss_bytes'] for r in selected),
            first_model_load_inside_timer=True)
    return dict(status='diagnostic_verified',kernel=meta['ref'],version=1,run_id=RUN,elapsed_seconds=summary['elapsed_seconds'],
        verified_trials=28,full_matches=0,reference_actions_verified=24,mode_repeat_action_groups_verified=7,
        modes=modes,remaining_comparison_matches=51,retained_comparison_matches=81,
        previous_timeout_reproduced=False,auto_adopt=False,
        next_step='Full-match replay with candidate on both colors and all weights before restarting remaining comparison',
        limits='First action only. Original also passed this run; prior timeout remains valid. No full-match equivalence or submission compliance established.')


def main(source):
    report=verify(source);raw=source/'files'/RUN
    destroot=HERE/'recovered'/RUN;binary=ROOT/'checkpoints/2026-09-30_cpu-startup-diagnostics'/RUN
    inventory={};items=read(source/'inventory.json');assert len(items)==412
    for filename,item in items.items():
        p=source/'files'/filename;relative=p.relative_to(raw)
        assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes']
        dest=(binary if p.suffix in ('.pth','.zip','.pyc') else destroot)/relative
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
        inventory[str(relative)]=dict(**item,stored=str(dest.relative_to(ROOT)))
    for name in ('defence-ai10.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json'):
        dest=destroot/name;shutil.copyfile(source/name,dest)
        inventory['@api/'+name]=dict(bytes=dest.stat().st_size,sha256=sha(dest),stored=str(dest.relative_to(ROOT)))
    report.update(output_files=412,output_bytes=sum(x['bytes'] for x in items.values()),api_artifacts=4)
    (HERE/'diagnostic_inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n')
    (HERE/'diagnostic_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
