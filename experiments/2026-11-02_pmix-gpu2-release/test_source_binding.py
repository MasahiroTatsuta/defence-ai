"""実Source497に結び付けたgate参照は改変を拒否する。"""
import json
import run_gates
H=run_gates.H
plan={'source_generation':'source497_v4','source_lock_sha256':run_gates.sha(H/'source497_template_binding_v4.json'),'source_reference_sha256':run_gates.sha(H/'source_input_reference.json')}
lock,ref,bundle=run_gates.source_artifacts(plan)
assert json.loads(ref.read_text())['archive']['sha256']==json.loads(lock.read_text())['source_archive_sha256']
assert bundle.is_file()
for role in ('Ctrain','Pmix','Pmix-route0','Pmix-route4'):
 doc=json.loads((H/f'notebook_{role}_source497_v4.ipynb').read_text());cell=doc['cells'][0]['source']
 assert "rglob('pmix_sources.zip')" in cell and 'UNBOUND TEMPLATE' in cell and "clock_path=verify_dir/'offset_clock.py'" in doc['cells'][3]['source']
try:run_gates.source_artifacts(dict(plan,source_reference_sha256='0'*64));raise AssertionError('changed reference accepted')
except ValueError:pass
try:run_gates.source_artifacts(dict(plan,source_generation='source497'));raise AssertionError('old ZIP lookup accepted')
except ValueError:pass
try:run_gates.source_artifacts(dict(plan,source_generation='source497_v2'));raise AssertionError('broken verifier import accepted')
except ValueError:pass
print('Source 497 gate binding: immutable reference accepted; altered SHA rejected')
