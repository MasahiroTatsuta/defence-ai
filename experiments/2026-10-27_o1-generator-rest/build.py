"""初回H4赤を継承し、残りH4青/B26赤青だけを固定する。旧原票・旧ソースは変更しない。"""
import argparse
import ast
import base64
import copy
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from common import HERE, ROOT, read, save, sha
sys.path.insert(0, str(ROOT))
from kaggle_nb.shared_source import build_bundle, install_bundle, verify_bundle

FIRST_CAMPAIGN = ROOT / "experiments/2026-10-27_o1-generator-native"


def initial_gate():
    c = read(FIRST_CAMPAIGN / "completion.json")
    v = read(FIRST_CAMPAIGN / "independent_verification.json")
    assert c["status"] == "first_native_pair_all_outputs_verified" and c["verified_matches"] == 2
    assert v["status"] == "passed_native_and_all_originals_reaudited"
    all_files = 0
    for entry in c["all_attempts"]:
        root = FIRST_CAMPAIGN / "runs" / entry["attempt"] / "job01/recovered"
        assert sha(root / "inventory.json") == entry["inventory_sha256"]
        for name, pin in read(root / "inventory.json").items():
            p = root / name
            assert p.stat().st_size == pin["bytes"] and sha(p) == pin["sha256"]
            all_files += 1
    root = FIRST_CAMPAIGN / "runs" / c["selected_attempt"] / "job01/recovered/files"
    receipt, = list(root.rglob("native_receipt.json"))
    return dict(status="inherited_first_pair_all_raw_verified", completion_sha256=sha(FIRST_CAMPAIGN / "completion.json"),
        independent_verification_sha256=sha(FIRST_CAMPAIGN / "independent_verification.json"), all_files=all_files,
        kernel_ref="masahirotatsuta/defence-ai445", version=1, seed=26710000, opponent="H4", color="Red",
        receipt_sha256=sha(receipt), evidence_inventory_sha256=sha(receipt.parent / "evidence_inventory.json"),
        completed_cases_inherited=2, old_case_reruns_authorized=0)


def build(seed_base):
    if (HERE / "campaign.json").exists():
        raise ValueError("固定済み計画の上書き禁止")
    gate = initial_gate()
    save(HERE / "inherited_first_pair_gate.json", gate)
    seeds = list(range(seed_base, seed_base+3))
    tokens = [re.compile(rb"(?<![0-9])"+str(seed).encode()+rb"(?![0-9])") for seed in seeds]
    pins, seen = {}, []
    for raw in subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).split(b"\0"):
        if not raw:
            continue
        p = ROOT / raw.decode()
        if p.suffix not in (".json", ".jsonl", ".csv", ".py", ".ipynb", ".md", ".yaml", ".yml", ".txt") or not p.is_file():
            continue
        value = p.read_bytes()
        for seed, token in zip(seeds, tokens):
            if token.search(value):
                seen.append(dict(seed=seed, path=str(p.relative_to(ROOT))))
        if b"seed" in value.lower():
            pins[str(p.relative_to(ROOT))] = dict(bytes=len(value), sha256=hashlib.sha256(value).hexdigest())
    if seen:
        raise ValueError("既使用または予約済みseed: "+repr(seen[:5]))
    save(HERE / "seed_audit.json", dict(status="unused_in_all_tracked_text_records", seeds=seeds,
         previous_seed_records=pins, prior_literal_matches=seen,
         source_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()))
    with tempfile.TemporaryDirectory(prefix="o1-rest-source-") as directory:
        temporary = Path(directory)
        prior = read(FIRST_CAMPAIGN / "source_input_reference.json")
        install_bundle(FIRST_CAMPAIGN / "bundles/shared_generator_sources.zip", prior,
                       temporary / "prior", temporary / "receipt.json")
        files = {name: temporary / "prior" / name for name in prior["files"]}
        for name in ("generator_score_rest_recorder.py", "generator_score_rest_runner.py"):
            files["project/kaggle_nb/"+name] = ROOT / "kaggle_nb" / name
        reference = build_bundle(files, HERE / "bundles/shared_generator_sources.zip")
    save(HERE / "source_input_reference.json", reference)
    spec = copy.deepcopy(read(FIRST_CAMPAIGN / "campaign.json"))
    binding = read(ROOT / "experiments/2026-10-26_d1-inference-first/campaign.json")["cpu_binding"]
    b26 = binding["packages"]["B26"]
    assert b26["certificate"]["epoch"] == 26 and b26["certificate"]["optimizer_updates"] == 13125
    assert b26["members"]["model.pth"] == "94c8437631cb7d545653b844ec237757de614652c1cb79e12246854a75bcb7e9"
    cards = [dict(id=identity, opponent=opponent, color=color, seed=seed, pool_index=index)
             for (identity, opponent, color, index), seed in zip((
                 ("H4_Blue", "H4", "Blue", 0), ("B26_Red", "B26", "Red", 3),
                 ("B26_Blue", "B26", "Blue", 2)), seeds)]
    protocol = copy.deepcopy(read(FIRST_CAMPAIGN / "protocol.json"))
    for key in ("seed", "color", "opponent", "source_reference_sha256", "first_pair_only", "further_cases_authorized_now"):
        protocol.pop(key, None)
    protocol.update(schema="o1-native-generator-rest-v1", conditions=cards,
        source_reference_sha256=sha(HERE / "source_input_reference.json"), inherited_first_pair=gate,
        inherited_original_deadline_utc=read(FIRST_CAMPAIGN / "stage_clock.json")["deadline_utc"],
        additional_native_cases=6, old_cases_rerun=0, sequential_all_recovery_gates=True,
        source_and_three_pairs_reserved_bytes=160*1024**2,
        diagnostic_pool_allocation=dict(initial_stage_held=64*1024**2, remaining_stage=160*1024**2,
                                        post_training_resource_remaining=288*1024**2, total=512*1024**2),
        b26_weight_sha256=b26["members"]["model.pth"], b26_certificate_sha256=b26["certificate_sha256"],
        b26_submission_policy_single_instance=True, b26_extra_outer_forward_and_sampling=0)
    save(HERE / "protocol.json", protocol)
    for card in cards:
        card["binding"] = dict(spec["binding"], seed=card["seed"], color=card["color"], opponent=card["opponent"],
             source_bundle_sha256=reference["archive"]["sha256"], protocol_sha256=sha(HERE / "protocol.json"),
             opponent_weight_sha256=b26["members"]["model.pth"] if card["opponent"] == "B26" else None)
    spec.update(jobs=cards, binding=cards[0]["binding"], protocol_sha256=sha(HERE / "protocol.json"),
        source_reference_sha256=sha(HERE / "source_input_reference.json"), inherited_first_pair=gate,
        kernel_inputs=["masahirotatsuta/defence-ai226", "masahirotatsuta/defence-ai401",
                       "masahirotatsuta/defence-ai270", "masahirotatsuta/defence-ai445"],
        opponent_binding=dict(packages=dict(B26=b26)), prior_retry_pool_bytes_consumed=0,
        predecessor_campaign=str(FIRST_CAMPAIGN.relative_to(ROOT)))
    old = read(ROOT / "experiments/2026-10-26_d1-inference-first/campaign.json")
    spec["archived_input_proofs"]["masahirotatsuta/defence-ai270"] = old["archived_input_proofs"]["masahirotatsuta/defence-ai270"]
    raw = FIRST_CAMPAIGN / "runs/002_pair/job01/recovered/files"
    receipt, = list(raw.rglob("native_receipt.json"))
    spec["archived_input_proofs"]["masahirotatsuta/defence-ai445"] = [dict(file_name=str(receipt.relative_to(raw)),
         sha256=sha(receipt), bytes=receipt.stat().st_size)]
    save(HERE / "campaign.json", spec)
    save(HERE / "stage_clock.json", read(FIRST_CAMPAIGN / "stage_clock.json"))
    freeze()
    print(dict(status="built_no_posts", jobs=[c["id"] for c in cards], seeds=seeds, source_members=len(reference["files"])))


def freeze():
    save(HERE / "build_manifest.json", dict(campaign_sha256=sha(HERE / "campaign.json"),
         protocol_sha256=sha(HERE / "protocol.json"), source_files={str(p.relative_to(ROOT)): sha(p) for p in
         [HERE / "source_input_reference.json", HERE / "seed_audit.json", HERE / "inherited_first_pair_gate.json"]
         + sorted(HERE.glob("*.py")) + [ROOT / "kaggle_nb/generator_score_rest_runner.py",
            ROOT / "kaggle_nb/generator_score_rest_recorder.py", ROOT / "kaggle_nb/generator_score_recorder.py"]}))


def old_cell(name):
    tree = ast.parse((FIRST_CAMPAIGN / "build.py").read_text())
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))


PUB_CELLS = old_cell("PUB_CELLS")
FIRST = old_cell("FIRST") + '''
gate=SPEC['inherited_first_pair']
receipts=[p for p in find_inputs('/kaggle/input','native_receipt.json') if sha(p)==gate['receipt_sha256']]
assert len(receipts)==1
prior=receipts[0].parent
assert read(receipts[0])['verified_matches']==2
assert sha(prior/'evidence_inventory.json')==gate['evidence_inventory_sha256']
for name,pin in read(prior/'evidence_inventory.json').items():
    assert (prior/name).stat().st_size==pin['bytes'] and sha(prior/name)==pin['sha256']
save(OUT/'inherited_first_pair_gate.json',gate)
'''
SECOND = old_cell("SECOND")
THIRD = old_cell("THIRD").replace("kaggle_nb.generator_score_runner", "kaggle_nb.generator_score_rest_runner")
FOURTH = old_cell("FOURTH")


def case_spec(kind):
    spec = copy.deepcopy(read(HERE / "campaign.json"))
    if kind != "sources":
        card, = [c for c in spec["jobs"] if c["id"] == kind]
        spec.update(binding=card["binding"], pool_index=card["pool_index"], condition_id=card["id"])
    return spec


def notebook(kind, dest, *, deadline_utc, source_input=None):
    ref = read(HERE / "source_input_reference.json")
    bootstrap = (ROOT / "kaggle_nb/shared_source.py").read_text()
    if kind == "sources":
        archive = Path(read(HERE / "campaign.json").get("source_archive_path", HERE/'bundles/shared_generator_sources.zip'))
        header = f"PAYLOAD={base64.b64encode(archive.read_bytes()).decode()!r}\nREFERENCE={ref!r}\nBOOTSTRAP={bootstrap!r}\n"
        cells = [header+PUB_CELLS[0]]+PUB_CELLS[1:]
    else:
        assert source_input
        header = f"SPEC={case_spec(kind)!r}\nREFERENCE={ref!r}\nBOOTSTRAP={bootstrap!r}\nDEADLINE_UTC={deadline_utc!r}\n"
        cells = [header+FIRST, SECOND, THIRD, FOURTH]
    for cell in cells:
        ast.parse(cell, feature_version=(3, 10))
    nb = dict(nbformat=4, nbformat_minor=5,
        metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3"), language_info=dict(name="python")),
        cells=[dict(cell_type="code", id="cell-"+str(i), metadata={}, source=s, execution_count=None, outputs=[])
               for i,s in enumerate(cells,1)])
    save(dest / "notebook.ipynb", nb)
    return [hashlib.sha256(s.encode()).hexdigest() for s in cells]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed-base", type=int, required=True)
    build(parser.parse_args().seed_base)
