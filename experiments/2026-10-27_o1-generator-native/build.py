"""固定R0・学習Generatorの初回通常/計測対。共通ソースを別のprivate saved Output Inputへ固定する。"""
import ast
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from common import HERE, ROOT, read, save, sha

sys.path.insert(0, str(ROOT))
from kaggle_nb.shared_source import build_bundle, install_bundle, verify_bundle, proof

OLD = ROOT / "experiments/2026-10-26_d1-inference-first"
PREP = ROOT / "experiments/2026-10-27_o1-measurement-first"
FROZEN = ROOT / ("experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/"
                 "reward_r1_main_retry2_20261020T035154Z")


def build(seed):
    if (HERE / "campaign.json").exists():
        raise ValueError("既存の固定研究を上書きしない")
    subprocess.run([sys.executable, str(PREP / "prepare.py"), "--verify"], check=True)
    # 既存の追跡対象台帳・Notebook・計画・ソースを全件読む。結果を見てseedを選ばない。
    audit_path = HERE / "seed_audit.json"
    resume = audit_path.exists()
    if resume:
        gate = read(HERE / "seed_audit_gate.json")
        assert gate["audit_sha256"] == sha(audit_path) and gate["seed"] == seed
        assert subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == gate["source_commit"]
        subprocess.run(["git", "diff", "--exit-code", "HEAD"], check=True, stdout=subprocess.DEVNULL)
        assert read(audit_path)["seed"] == seed and not read(audit_path)["prior_literal_matches"]
    paths = [] if resume else subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).split(b"\0")
    import re
    token = re.compile(rb"(?<![0-9])" + str(seed).encode() + rb"(?![0-9])")
    scanned, matches = {}, []
    for raw in paths:
        if not raw:
            continue
        p = ROOT / raw.decode()
        if p.suffix not in (".json", ".jsonl", ".csv", ".py", ".ipynb", ".md", ".yaml", ".yml", ".txt") or not p.is_file():
            continue
        data = p.read_bytes()
        if token.search(data):
            matches.append(str(p.relative_to(ROOT)))
        if b"seed" in data.lower():
            scanned[str(p.relative_to(ROOT))] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    if matches:
        raise ValueError("既存記録にseedが存在: " + repr(matches[:8]))
    if not resume:
        save(audit_path, dict(status="unused_in_all_tracked_text_records", seed=seed,
             prior_tracked_seed_records=scanned, prior_literal_matches=matches,
             reserved_for="one R0-H4 Red normal/measured diagnostic pair; no performance credit"))
        save(HERE / "seed_audit_gate.json", dict(audit_sha256=sha(audit_path), seed=seed,
             source_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()))
    old = read(OLD / "campaign.json")
    previous = ROOT / "experiments/2026-10-27_source-reference-score-probe"
    archive = HERE / "bundles/shared_generator_sources.zip"
    with tempfile.TemporaryDirectory(prefix="o1-native-build-") as temporary:
        temporary = Path(temporary)
        install_bundle(previous / "bundles/shared_sources_e67677a2a2a53dc9.zip",
                       read(previous / "source_bundle_reference.json"), temporary / "prior", temporary / "receipt.json")
        sources = {name: temporary / "prior" / name for name in read(previous / "source_bundle_reference.json")["files"]}
        for name in ("generator_score_runner.py", "generator_score_recorder.py"):
            sources["project/kaggle_nb/" + name] = ROOT / "kaggle_nb" / name
        for path in (FROZEN / "repo").rglob("*"):
            if path.is_file() and path.suffix in (".py", ".json", ".yaml", ".yml"):
                sources["frozen/repo/" + str(path.relative_to(FROZEN / "repo"))] = path
        for path in (FROZEN / "module").rglob("*"):
            if path.is_file() and path.suffix in (".py", ".json"):
                sources["frozen/module/" + str(path.relative_to(FROZEN / "module"))] = path
        for name in ("pool_models.py", "training_adapter.py", "io_utils.py", "frozen_policy.py"):
            sources["frozen_helpers/" + name] = FROZEN / "helpers" / name
        sources["frozen/config.json"] = FROZEN / "smoke/R0/config.json"
        sources["frozen/binding.json"] = FROZEN / "binding.json"
        if archive.exists():
            reference = read(HERE / "source_input_reference.json")
            verify_bundle(archive, reference)
            assert reference["files"] == {n:proof(p.read_bytes()) for n,p in sources.items()}
        else:
            reference = build_bundle(sources, archive)
    save(HERE / "source_input_reference.json", reference)
    with ZipFile(ROOT / "submissions/learnerr0_e30_20261027_ready.zip") as z:
        members = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
    bindings = dict(seed=seed, color="Red", opponent="H4", agent_zip_sha256=sha(ROOT / "submissions/learnerr0_e30_20261027_ready.zip"),
                    environment_source_sha256=sha(FROZEN / "repo/handyrl/envs/ASRC/ASRCAISim1.py"),
                    source_bundle_sha256=reference["archive"]["sha256"])
    protocol = dict(schema="o1-native-generator-first-pair-v1", source_reference_sha256=sha(HERE / "source_input_reference.json"),
        seed=seed, color="Red", opponent="H4", order=["normal", "measured"], tolerance=0,
        teacher="legacy unchanged binary outcome; measured U is sidecar only", learning=False,
        weight_sha256="c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14",
        stage_wall_seconds_cap=14400, case_outer_seconds_cap=1800,
        source_publisher_all_raw_cap_bytes=16*1024**2, native_pair_all_raw_cap_bytes=48*1024**2,
        native_output_cap_bytes=46*1024**2, cpu_all_retry_raw_pool_bytes=128*1024**2,
        expected_generation_seed_hook="same managerConfigReplacer seed/_pool_generation_seed as frozen pool_hooks",
        matchmaker="frozen PoolMatchMaker B index1 H4 Red, central seed; fixed R0, no learner updates",
        exploration="first Worker wid1/cycle1 frozen epsilon formula", deterministic=False,
        original_generator_source_sha256=sha(FROZEN / "repo/handyrl/generation.py"),
        original_generator_adapter_sha256=sha(FROZEN / "helpers/training_adapter.py"),
        known_saved_record_hidden_in=False, hidden_capture="observe actual inference input/output; do not change replay setting",
        source_publisher_is_private=True, all_source_originals_retained=True, output_sources_are_references=True,
        official_action_seconds=3.0, memory_gib=7.5, cpu=4, gpu=False, offline=True, model_warmup=False,
        all_output_and_saved_four_cells_audit_required=True, first_pair_only=True, further_cases_authorized_now=0,
        failed_partial_duplicate_performance_credit=0)
    save(HERE / "protocol.json", protocol)
    bindings["protocol_sha256"] = sha(HERE / "protocol.json")
    keys = ("bundle_environment", "bundle_files", "bundle_manifest_sha256", "distribution", "docker_image",
            "dataset_input", "dataset_input_version", "archived_input_proofs")
    spec = {k: old[k] for k in keys}
    spec.update(scope="2026-10-27_o1-study", binding=bindings, agent_members=members,
                weight_sha256=protocol["weight_sha256"], native_output_cap_bytes=protocol["native_output_cap_bytes"],
                kernel_inputs=["masahirotatsuta/defence-ai226", "masahirotatsuta/defence-ai401"],
                agent_zip_name="learnerr0_e30_20261022_candidate.zip",
                protocol_sha256=sha(HERE / "protocol.json"), source_reference_sha256=sha(HERE / "source_input_reference.json"),
                budget=read(PREP / "preparation/budget_report.json"), approval_sha256=sha(PREP / "approval.json"),
                source_publisher_all_raw_cap_bytes=protocol["source_publisher_all_raw_cap_bytes"],
                native_pair_all_raw_cap_bytes=protocol["native_pair_all_raw_cap_bytes"],
                cpu_all_retry_raw_pool_bytes=protocol["cpu_all_retry_raw_pool_bytes"],
                performance_samples_added=0, new_training_runs=0, competition_submission=False)
    prior_zip = ROOT / "experiments/2026-10-22_r0-final-zip/runs/001_zip_001_a01/job01/recovered"
    receipt, = list((prior_zip / "files").rglob("pool_receipt.json"))
    spec["archived_input_proofs"]["masahirotatsuta/defence-ai401"] = [dict(
        file_name=str(receipt.relative_to(prior_zip / "files")), sha256=sha(receipt), bytes=receipt.stat().st_size)]
    save(HERE / "campaign.json", spec)
    save(HERE / "build_manifest.json", dict(campaign_sha256=sha(HERE / "campaign.json"),
         protocol_sha256=sha(HERE / "protocol.json"), source_archive=reference["archive"],
         source_files={str(p.relative_to(ROOT)): sha(p) for p in
             [HERE / "source_input_reference.json", HERE / "seed_audit.json"] + sorted(HERE.glob("*.py"))
             + [ROOT / "kaggle_nb/generator_score_runner.py", ROOT / "kaggle_nb/generator_score_recorder.py"]}))
    print(json.dumps(dict(status="built_no_posts", seed=seed, members=len(reference["files"]),
                          source_archive_bytes=reference["archive"]["bytes"])))


PUB_CELLS = [
'''import base64,hashlib,json,time
from pathlib import Path
from datetime import datetime,timezone
OUT=Path('/kaggle/working/o1_generator_shared_sources');OUT.mkdir()
archive=OUT/'shared_generator_sources.zip'
archive.write_bytes(base64.b64decode(PAYLOAD,validate=True))
assert archive.stat().st_size==REFERENCE['archive']['bytes']
assert hashlib.sha256(archive.read_bytes()).hexdigest()==REFERENCE['archive']['sha256']
print('OUT',datetime.now(timezone.utc).isoformat(),'source archive received',flush=True)
''',
'''namespace={};exec(BOOTSTRAP,namespace)
namespace['verify_bundle'](archive,REFERENCE)
print('OUT',datetime.now(timezone.utc).isoformat(),'all source members verified',flush=True)
''',
'''(OUT/'source_input_reference.json').write_text(json.dumps(REFERENCE,sort_keys=True)+chr(10))
(OUT/'receipt.json').write_text(json.dumps(dict(status='sources_verified',archive_sha256=REFERENCE['archive']['sha256'],native_matches=0,training=0))+chr(10))
''',
'''assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<6*1024**2
print('OUT',datetime.now(timezone.utc).isoformat(),'source Input complete; API recovery pending',flush=True)
''']

FIRST = '''import hashlib,json,os,shutil,sys,time,uuid
from pathlib import Path
from datetime import datetime,timezone
STARTED=time.monotonic()
DEADLINE=STARTED+(datetime.fromisoformat(DEADLINE_UTC)-datetime.now(timezone.utc)).total_seconds()
assert DEADLINE>STARTED+60,'stage deadline exhausted before native start'
OUT=Path('/kaggle/working')/('o1_generator_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6]);OUT.mkdir()
namespace={};exec(BOOTSTRAP,namespace)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def matches(root,name):
    found=[];seen=set()
    for directory,dirs,names in os.walk(root,followlinks=True):
        stat=os.stat(directory);key=(stat.st_dev,stat.st_ino)
        if key in seen:dirs[:]=[];continue
        seen.add(key)
        if name in names:found.append(Path(directory)/name)
    return found
archives=[p for p in matches('/kaggle/input','shared_generator_sources.zip') if sha(p)==REFERENCE['archive']['sha256']]
assert len(archives)==1,'fixed source Input missing or ambiguous'
SOURCE_ARCHIVE=archives[0];SOURCE=Path('/tmp')/('sources_'+OUT.name)
namespace['install_bundle'](SOURCE_ARCHIVE,REFERENCE,SOURCE,OUT/'source_reference.json')
HELPERS=SOURCE/'helpers'
sys.path[:0]=[str(SOURCE/'project'),str(SOURCE/'frozen_helpers'),str(SOURCE/'frozen/module'),str(HELPERS)]
from evidence import save,read,sha
from artifacts import VENV,find_inputs,probe_offline,extract_zip
from distribution import select_distribution
from runtime import run
save(OUT/'source_input_reference.json',REFERENCE)
SPEC['worker_session']=OUT.name;save(OUT/'campaign.json',SPEC)
assert not VENV.exists() and shutil.disk_usage(OUT).free>=12*1024**3
network=probe_offline()
bundles=[p.parent for p in find_inputs('/kaggle/input','bundle_manifest.json') if sha(p)==SPEC['bundle_manifest_sha256']]
assert len(bundles)==1
BUNDLE=bundles[0]
for name,pin in SPEC['bundle_files'].items():assert sha(BUNDLE/name)==pin,name
DIST=select_distribution('/kaggle/input',SPEC['distribution'])
shutil.copy2(BUNDLE/'bundle_manifest.json',OUT/'input_bundle_manifest.json')
save(OUT/'distribution_manifest.json',SPEC['distribution'])
EVAL=Path('/tmp')/('eval_'+OUT.name);EVAL.mkdir()
for name in SPEC['bundle_files']:
    if name.startswith('payload/eval/'):
        p=EVAL/name.removeprefix('payload/eval/');p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BUNDLE/name,p)
agents=[p for p in find_inputs('/kaggle/input',SPEC['agent_zip_name']) if sha(p)==SPEC['binding']['agent_zip_sha256']]
assert len(agents)==1,'fixed R0 ZIP Input missing or ambiguous'
AGENT_ZIP=agents[0]
extract_zip(AGENT_ZIP,EVAL/'SubmissionAgent',SPEC['agent_members'],SPEC['binding']['agent_zip_sha256'])
save(OUT/'inputs_checked.json',dict(network_check=network,source_archive_sha256=sha(SOURCE_ARCHIVE),runtime_bundle_sha256=sha(BUNDLE/'bundle_manifest.json')))
print('OUT',datetime.now(timezone.utc).isoformat(),'fixed sources and offline inputs checked',flush=True)
'''
SECOND = '''run([sys.executable,str(HELPERS/'restore_runtime.py'),str(BUNDLE/'runtime.tar.gz'),str(OUT/'input_bundle_manifest.json')],OUT/'restore_runtime.log',timeout=2700,deadline=DEADLINE)
PY=str(VENV/'bin/python')
env=dict(os.environ,MPLBACKEND='Agg',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=os.pathsep.join([str(SOURCE/'project'),str(SOURCE/'frozen_helpers'),str(SOURCE/'frozen/module'),str(HELPERS),str(EVAL)]),PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
run([PY,str(HELPERS/'check_runtime.py'),str(OUT/'environment.json'),str(OUT/'distribution_manifest.json'),str(DIST)],OUT/'environment.log',timeout=300,deadline=DEADLINE,cwd=EVAL,env=env)
assert read(OUT/'environment.json')==SPEC['bundle_environment']
print('OUT',datetime.now(timezone.utc).isoformat(),'CPU4/offline environment verified',flush=True)
'''
THIRD = '''for mode in ('normal','measured'):
    command=[PY,'-B','-m','kaggle_nb.generator_score_runner','--source',str(SOURCE),'--out',str(OUT/mode),'--repo',str(Path('/tmp')/(mode+'_'+OUT.name)),'--spec',str(OUT/'campaign.json'),'--reference',str(OUT/'source_input_reference.json'),'--bundle',str(SOURCE_ARCHIVE),'--agent-zip',str(AGENT_ZIP),'--mode',mode]
    run(command,OUT/(mode+'.log'),timeout=1800,deadline=DEADLINE,cwd=EVAL,env=env)
    assert read(OUT/mode/'process_end.json')['completed']
    print('OUT',datetime.now(timezone.utc).isoformat(),mode,'Generator complete',flush=True)
'''
FOURTH = '''from kaggle_nb.check_terminal_score_neutrality import check_pair
checks=check_pair(OUT/'normal/manifest.json',OUT/'measured/manifest.json',binding=SPEC['binding'],manifest_sha256={mode:sha(OUT/mode/'manifest.json') for mode in ('normal','measured')},source_bundle=SOURCE_ARCHIVE)
assert checks['status']=='passed_native'
save(OUT/'native_checks.json',checks)
save(OUT/'native_receipt.json',dict(status='native_complete_pending_api_recovery',verified_matches=2,performance_samples_added=0,source_archive_sha256=sha(SOURCE_ARCHIVE)))
save(OUT/'evidence_inventory.json',{str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p!=OUT/'evidence_inventory.json'})
assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=SPEC['native_output_cap_bytes']
print('OUT',datetime.now(timezone.utc).isoformat(),'native pair passed; all-output API recovery pending',flush=True)
'''


def notebook(kind, dest, *, deadline_utc, source_input=None):
    reference = read(HERE / "source_input_reference.json")
    bootstrap = (ROOT / "kaggle_nb/shared_source.py").read_text()
    if kind == "sources":
        header = f"PAYLOAD={base64.b64encode((HERE/'bundles/shared_generator_sources.zip').read_bytes()).decode()!r}\nREFERENCE={reference!r}\nBOOTSTRAP={bootstrap!r}\n"
        cells = [header + PUB_CELLS[0]] + PUB_CELLS[1:]
    else:
        assert source_input
        header = f"SPEC={read(HERE/'campaign.json')!r}\nREFERENCE={reference!r}\nBOOTSTRAP={bootstrap!r}\nDEADLINE_UTC={deadline_utc!r}\n"
        cells = [header + FIRST, SECOND, THIRD, FOURTH]
    for source in cells:
        ast.parse(source, feature_version=(3, 10))
    result = dict(nbformat=4, nbformat_minor=5,
        metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3"), language_info=dict(name="python")),
        cells=[dict(cell_type="code", id="cell-"+str(i), metadata={}, source=v, execution_count=None, outputs=[]) for i, v in enumerate(cells, 1)])
    save(dest / "notebook.ipynb", result)
    return [hashlib.sha256(s.encode()).hexdigest() for s in cells]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", required=True, type=int)
    build(parser.parse_args().seed)
