"""疎通の実原票再検査を本学習1群へ拡張した候補を固定する。"""
import ast
from pathlib import Path
H=Path(__file__).resolve().parent;src=(H/'native_verify_single.py').read_text();out=H/'native_main_verify.py'
if out.exists():raise FileExistsError(out)
replacements={
 'if mode != "smoke": raise ValueError("Pmix preparation only supports smoke")':'if mode != "main": raise ValueError("main-only verification")',
 'if usage(out) > 1024**3: raise ValueError("GPU全出力枠1GiB超過")':'if usage(out) > 480*1024**2: raise ValueError("main notebook output exceeds 480 MiB")',
 'if selected not in ("Ctrain", "Pmix", "Pmix-route0", "Pmix-route4"):raise ValueError("unknown selected arm")':'if selected not in ("Ctrain", "Pmix"):raise ValueError("unknown main arm")',
 'report, ready, clock = [read(root / n) for n in ("arm_report.json", "ready.json", "clock.json")]':'report, ready, clock = [read(root / n) for n in ("arm_report.json", "ready.json", "clock.json")]\n        from native_main_single import validate_report\n        validate_report(report, read(root / "process_end.json"))\n        if len(ready.get("workers", [])) != 2 or ready.get("gpu_uuid") != report.get("gpu_uuid") or "T4" not in ready.get("gpu_name", ""):\n            raise ValueError("main worker or GPU readiness differs")'
}
for old,new in replacements.items():
 if src.count(old)!=1:raise ValueError('single-arm verifier contract changed')
 src=src.replace(old,new)
ast.parse(src,feature_version=(3,10));out.write_text(src);print('main CPU verifier candidate generated; no GPU execution or release')
