"""本学習のCPU検査候補が必須再検査を保持することを構文とguardで検査。"""
import ast
from pathlib import Path
H=Path(__file__).resolve().parent;code=(H/'native_main_verify.py').read_text();tree=ast.parse(code,feature_version=(3,10))
assert tree and 'validate_report(report, read(root / "process_end.json"))' in code
for marker in ('validate_probe(record)','check_episode_blocks(file, ep, audit_moments','teacher["arm"] != "Ctrain"','model.load_state_dict(final, strict=True)','select_checkpoint(checkpoints, 1800 if mode == "smoke" else 10800','480*1024**2'):
 assert marker in code,marker
assert 'if mode != "main"' in code and 'len(ready.get("workers", [])) != 2' in code
print('main CPU verifier: syntax, terminal teacher, retained/pruned evidence, strict weights and cap retained')
