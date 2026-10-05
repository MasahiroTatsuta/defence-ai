"""Pure standard-library checks; never load pickle or start a model locally."""
import ast
import base64
import struct
from campaign_common import *
sys.path.append(str(FROZEN/'helpers'))
from diagnose_hidden import compare
import verify_campaign

def main():
    p = plan();raw = struct.pack('<f',0.)*512;changed = struct.pack('<f',1.)+raw[4:]
    a = ['tuple',[['array','<f4',[512],raw.hex()]]]
    b = ['tuple',[['array','<f4',[512],changed.hex()]]]
    assert compare(a,a)['bytes_equal'] and compare(a,b)['unequal_components'] == 1
    assert compare(a,b)['max_absolute_difference'] == 1
    bad = ['array','<f4',[512],(struct.pack('<f',float('nan'))+raw[4:]).hex()]
    try:compare(bad,a)
    except AssertionError:pass
    else:raise AssertionError('NaN accepted')
    nb = read(ROOT/p['jobs'][0]['notebook']);cells = codes(nb);assert len(cells) == 4
    for code in cells:ast.parse(code)
    embedded, = [ast.literal_eval(n.value) for n in ast.parse(cells[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id == 'EMBEDDED_SNAPSHOT']
    blob = base64.b64decode(embedded,validate=True)
    assert blob == (ROOT/p['snapshots'][1]['source_file']).read_bytes()
    assert hashlib.sha256(blob).hexdigest() == p['snapshots'][1]['sha256']
    assert p['jobs'][0]['kernel_inputs'] == ['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11','masahirotatsuta/defence-ai64']
    for f in HERE.glob('*.py'):ast.parse(f.read_text())
    assert 'torch' not in sys.modules and 'numpy' not in sys.modules
    save(HERE/'verification.json',dict(status='passed',campaign_id=p['campaign_id'],
        checks=['pins_and_snapshot_SHA','four_cells_AST','all_helpers_AST_and_verifier_import','independent_raw_hidden_difference',
            'NaN_rejected','embedded_snapshot_bytes_exact','completed_inputs_only'],
        implementation_sha256={f.name:sha(f) for f in HERE.glob('*.py')},real_model_started=False))
    print('軽量7群合格・保存snapshot同梱bytes一致・モデル未実行')

if __name__ == '__main__':main()
