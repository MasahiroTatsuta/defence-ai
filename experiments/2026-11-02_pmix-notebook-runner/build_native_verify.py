"""固定済みSource475のnative検査をPmix四群へ移植。元Sourceは不変。"""
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
src=ROOT/'experiments/2026-11-02_pmix-pipeline/candidate/native_verify.py'
def patch(s,a,b):
 if s.count(a)!=1:raise ValueError('native verify contract changed: '+a[:70])
 return s.replace(a,b,1)
def main():
 out=H/'native_verify_pmix.py'
 if out.exists():raise FileExistsError('existing native verify')
 s=src.read_text()
 s=patch(s,'    from control_contract import verify_clock, select_checkpoint','    from control_contract import select_checkpoint\n    from offset_clock import verify_clock')
 s=patch(s,'    for arm in ("Ctrain", "O1_raw"):', '    for arm in ("Ctrain", "Pmix", "Pmix-route0", "Pmix-route4"):')
 s=patch(s,'        if mode=="smoke":\n            from terminal_batch import validate_fixed_batch_report', '        if mode=="smoke" and arm in ("Ctrain", "Pmix"):\n            from terminal_batch import validate_fixed_batch_report')
 s=patch(s,'        timing = verify_clock(root, report, clock)', '        offset = 4 if arm == "Pmix-route4" else 0\n        timing = verify_clock(root, report, clock, offset)')
 s=patch(s,'            target = utility if arm == "O1_raw" else record["legacy_outcome"]', '            target = record["legacy_outcome"]')
 s=patch(s,'            if teacher["arm"] != arm or teacher["dense_actor_return_weight"] != 1:', '            if teacher["arm"] != "Ctrain" or teacher["dense_actor_return_weight"] != 1:')
 s=patch(s,'            if info["index"] != index or info["seed"] != cfg["pool"]["seed"] + index:', '            if info["index"] != index + offset or info["seed"] != cfg["pool"]["seed"] + index + offset:')
 s=patch(s,'    if mode == "smoke" and scenarios["Ctrain"] != scenarios["O1_raw"]:', '    if mode == "smoke" and scenarios["Ctrain"] != scenarios["Pmix"]:')
 s=patch(s,'    save(out / "native_verification.json", dict(status="passed", mode=mode, arms=result,', '    if len({read(out / mode / arm / "arm_report.json")["gpu_uuid"] for arm in result}) != 1:\n        raise ValueError("GPU UUID differs")\n    save(out / "native_verification.json", dict(status="passed", mode=mode, arms=result,')
 s=patch(s,'    if sys.platform != "linux" or sys.version_info[:2] != (3, 10):','    if mode != "smoke": raise ValueError("Pmix preparation only supports smoke")\n    if sys.platform != "linux" or sys.version_info[:2] != (3, 10):')
 s=patch(s,'            info = ep["generation"]','''            info = ep["generation"]
            from pmix_route import opponent, C0_MODEL_SHA, B26_MODEL_SHA
            expected_kind = opponent("Ctrain" if arm == "Ctrain" else "Pmix", info["index"])
            adapter = ep["adapter"]
            if info.get("opponent_kind") != expected_kind or adapter.get("opponent_kind") != expected_kind:
                raise ValueError("opponent route mismatch")
            if expected_kind in ("C0", "B26"):
                expected_sha = C0_MODEL_SHA if expected_kind == "C0" else B26_MODEL_SHA
                if adapter.get("verified_opponent_weight_sha256") != expected_sha or adapter.get("submitted_policy_calls", 0) < 1:
                    raise ValueError("fixed opponent verification missing")
            elif adapter.get("verified_opponent_weight_sha256") is not None:
                raise ValueError("unexpected H4 weight")''')
 out.write_text(s)
if __name__=='__main__':main()
