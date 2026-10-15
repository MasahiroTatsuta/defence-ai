"""回収後の独立stdlib検査。native/MLのimportもAPIアクセスも行わない。"""
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE = REPO/'experiments/2026-10-16_loss-diagnostics-retry1'


def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def canonical(v): return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
def rows(p):
    with gzip.open(p, 'rt') as f:
        for line in f: yield json.loads(line)


def normalizer(ids):
    managers, coordinates = {}, {}
    uuid = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', re.I)
    def norm(v, key=None):
        if isinstance(v, dict):
            if key == 'crs' and set(v) == {'m','e','valid'} and v['valid'] is True and all(
                    isinstance(v[k], str) and uuid.fullmatch(v[k]) for k in ('m','e')):
                m, e = v['m'], v['e']
                if m not in managers: managers[m] = f'CRS_MANAGER_{len(managers):04d}'
                if (m,e) not in coordinates: coordinates[m,e] = f'CRS_{len(coordinates):04d}'
                return dict(m=managers[m], e=coordinates[m,e], valid=True)
            return {ids.get(k,k): norm(v[k],k) for k in sorted(v)}
        if isinstance(v, list): return [norm(x) for x in v]
        return ids.get(v,v) if isinstance(v,str) else v
    return norm


def main():
    spec = read(SOURCE/'campaign.json'); job = spec['jobs'][0]
    archive = SOURCE/'job01/recovered'
    inventory = read(archive/'inventory.json')
    actual = {str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p.name != 'inventory.json'}
    assert set(inventory) == actual
    for name, record in inventory.items():
        p = archive/name
        assert not p.is_symlink() and p.resolve().is_relative_to(archive.resolve())
        assert p.stat().st_size == record['bytes'] and sha(p) == record['sha256'], name
    index = read(archive/'output-index.json')
    names = [r.get('fileName') or r['fileNameNullable'] for r in index]
    assert len(names) == len(set(names))
    assert {'files/'+n for n in names} == {p for p in actual if p.startswith('files/')}
    m = read(archive/'metadata.json'); status = read(archive/'status.json')['status']
    assert m['id'] == read(HERE/'accepted.json')['kernel_id'] == 138878748
    assert m['currentVersionNumber'] == 1 and m['isPrivate']
    assert all(m[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    assert m['dockerImage'] == spec['docker_image']
    assert m['kernelDataSources'] == [spec['kernel_input']]
    assert m['datasetDataSources'] == [spec['dataset_input']]
    assert not m['competitionDataSources'] and not m['modelDataSources']
    def cells(nb):
        return [''.join(c['source']) if isinstance(c['source'],list) else c['source']
                for c in nb['cells'] if c['cell_type'] == 'code']
    assert len(cells(read(archive/'notebook.ipynb'))) == 4
    assert cells(read(archive/'notebook.ipynb')) == cells(read(REPO/job['notebook']))
    root, = (archive/'files').glob(job['run_prefix']+'*')
    assert read(root/'campaign.json') == spec
    for name, digest in spec['helpers_sha256'].items(): assert sha(root/'helpers'/name) == digest
    report = dict(kernel='masahirotatsuta/defence-ai251', kernel_id=m['id'], version=1,
        remote_status=status, raw_files=len(names), total_archived_files=len(actual),
        archived_bytes=sum(v['bytes'] for v in inventory.values()), inventory_sha256=sha(archive/'inventory.json'),
        saved_code_cpu_offline_input_verified=True, local_native_execution=False,
        full_matches=0, performance_samples_added=0, subsequent_jobs_started=0)
    if status == 'complete':
        receipt = read(root/'phase1_receipt.json'); pair = read(root/'pair_1.json')
        assert receipt['verified_cold_prefix'] == 2 and receipt['verified_full_matches'] == 0
        assert receipt['verified_pairs'] == 1 and receipt['performance_samples_added'] == 0
        assert pair['status'] == 'passed' and pair['exact'] and pair['float_tolerance'] == 0
        paths = [root/'matches'/(c['phase']+'_'+c['pair_id']+'_'+c['variant']) for c in job['cards']]
        metrics = [read(p/'metrics.json') for p in paths]
        for key in ('cpu_identity','cpu_affinity','worker_session','torch_config','initial_rng','final_rng'):
            assert metrics[0][key] == metrics[1][key], key
        counts = {}
        for name in ('common.jsonl.gz','trace.jsonl.gz','truth_events.jsonl.gz'):
            norms = [normalizer(read(p/'track_ids_final.json')) for p in paths]
            count = 0
            for a,b in itertools.zip_longest(*(rows(p/name) for p in paths)):
                assert a is not None and b is not None
                assert canonical(norms[0](a)) == canonical(norms[1](b)), (name,count)
                count += 1
            counts[name] = count
        assert counts == pair['compared_rows']
        timing, rss = {}, []
        for p,c,metric in zip(paths,job['cards'],metrics):
            assert metric['completed'] and metric['failure'] is None and metric['card'] == c
            assert metric['shadow_only'] and metric['includes_first_model_load'] and not metric['model_warmup']
            assert metric['python_version'][:2] == [3,10] and len(metric['cpu_affinity']) <= 4
            assert metric['pending_deploy_records'] == 0
            assert 0 < metric['peak_rss_bytes'] < 7.5*1024**3
            rss.append(metric['peak_rss_bytes'])
            timing[c['variant']] = {}
            for name in ('team_action_seconds','conservative_team_seconds'):
                values = [t for team in ('Red','Blue') for t in metric[name][team]]
                assert len(values) == 2 and all(math.isfinite(t) and 0 <= t < 3 for t in values)
                timing[c['variant']][name] = max(values)
            assert read(p/'trace_manifest.json')['steps'] == 1
            assert not (p/'0/validation_results.json').exists()
        for r in rows(paths[1]/'decisions.jsonl.gz'): assert r['original_action'] == r['applied_action']
        assert not list(rows(paths[0]/'decisions.jsonl.gz'))
        with zipfile.ZipFile(root/'submission'/spec['l50_zip_name']) as z:
            assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()} == spec['l50_files']
        assert sha(root/'submission'/spec['l50_zip_name']) == spec['l50_zip_sha256']
        report.update(status='cold_pair_independently_verified', prefixes_verified=2,
            compared_rows=counts, timing_seconds=timing, peak_rss_bytes=max(rss),
            shadow_counts=pair['shadows'], cpp_internal_rng_captured=False,
            shadow_geometry_replay='verified by recorded Python3.10 worker; not rerun natively on Mac')
    else:
        report.update(status='failed_raw_outputs_independently_verified', prefixes_verified=0,
            summary=read(root/'summary.json'))
    (HERE/'independent_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == '__main__': main()
