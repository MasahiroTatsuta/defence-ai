"""Empty/error/interrupted GET and active-lane failure regressions."""
import ast
import copy
import io
import math
from pathlib import Path
import statistics
import tempfile
import textwrap
import urllib.error
from unittest.mock import patch
from campaign_common import *
import controller
import remote
from verify_campaign import aggregate


def api_fixture():
    old=ROOT/'experiments/2026-10-06_ep1-progress-recovery/job05'
    return read(old/'latest-status.json'),dict(metadata=read(old/'latest-metadata.json'),
        blob=dict(source=(old/'latest-notebook.ipynb').read_text()))


def empty_archive():
    job=plan()['jobs'][0]
    for status in ('error','complete'):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'job';dest.mkdir()
            s,pull=api_fixture();s=dict(s,status=status)
            with patch.object(remote,'directory',return_value=dest),patch.object(remote,'current',return_value=(s,pull)),patch.object(remote,'fetch_files',return_value=([],'[]')):
                assert remote.archive(job,'fixture') is None
                inventory=read(dest/'recovered/inventory.json')
                assert len(inventory)==6 and all(n.startswith('api/') for n in inventory)
                assert read(dest/'recovered/status.json')['status']==status
                pins={str(f):sha(f) for f in (dest/'recovered').iterdir()}
                assert remote.archive(job,'fixture') is None
                assert {str(f):sha(f) for f in (dest/'recovered').iterdir()}==pins
                changed=copy.deepcopy(pull);changed['metadata']['id']=-1
                with patch.object(remote,'current',return_value=(s,changed)):
                    try:remote.archive(job,'fixture')
                    except AssertionError:pass
                    else:raise AssertionError('saved API original overwritten')
                assert {str(f):sha(f) for f in (dest/'recovered').iterdir()}==pins


def interrupted_archive():
    job=plan()['jobs'][0];s,pull=api_fixture();s=dict(s,status='complete')
    prefix=job['run_prefix']+'fixture'
    files=[dict(fileName=prefix+'/one',url='https://fixture/one'),dict(fileName=prefix+'/two',url='https://fixture/two')]
    requested=[]
    class Interrupted(io.BytesIO):
        def read(self,n=-1):
            if self.tell():raise urllib.error.URLError('fixture interrupted')
            return super().read(2)
    def urlopen(url):
        requested.append(url)
        if len(requested)==2:return Interrupted(b'second')
        return io.BytesIO(b'first' if url.endswith('/one') else b'second')
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/'job';dest.mkdir()
        with patch.object(remote,'directory',return_value=dest),patch.object(remote,'current',return_value=(s,pull)),patch.object(remote,'fetch_files',return_value=(files,'[]')),patch.object(remote.urllib.request,'urlopen',side_effect=urlopen):
            try:remote.archive(job,'fixture')
            except urllib.error.URLError:pass
            else:raise AssertionError('partial download accepted')
            archive=dest/'recovered';one=archive/'files'/prefix/'one';two=archive/'files'/prefix/'two'
            assert one.read_bytes()==b'first' and not two.exists()
            assert not (archive/'inventory.json').exists()
            assert len([f for f in archive.iterdir() if f.is_file()])==6
            run=remote.archive(job,'fixture')
            assert run==archive/'files'/prefix and two.read_bytes()==b'second'
            assert requested==['https://fixture/one','https://fixture/two','https://fixture/two']
            inventory=read(archive/'inventory.json');assert len(inventory)==8
            before=sha(archive/'inventory.json');one.write_bytes(b'changed')
            try:remote.archive(job,'fixture')
            except AssertionError:pass
            else:raise AssertionError('changed completed output accepted')
            assert sha(archive/'inventory.json')==before and len(requested)==3


def lane_regressions():
    p=plan();jobs=copy.deepcopy(p['jobs'][:3]);p=dict(p,jobs=jobs)
    # Real controller and real transport, with only external API and success
    # verifier stubbed. The successful lane isn't an actual competition result.
    for kind in ('empty_error','archive_assert','network_interrupted','source_mismatch','empty_complete'):
        with tempfile.TemporaryDirectory() as tmp:
            here=Path(tmp)
            def directory(job):return here/job['name']
            for j in jobs[:2]:save(directory(j)/'launch/launch_report.json',dict(status='fixture'))
            s,pull=api_fixture();attempts=[]
            def current(job,tok):
                if kind=='source_mismatch' and job['job']==1:raise AssertionError('fixture source mismatch')
                return dict(s,status=('complete' if job['job']==2 or kind=='empty_complete' else 'error')),pull
            def fetch(owner,slug,tok):return [],'[]'
            real_archive=remote.archive
            def archive(job,tok):
                attempts.append(job['job'])
                if job['job']==1 and kind=='archive_assert':raise AssertionError('fixture integrity failure')
                if job['job']==1 and kind=='network_interrupted' and attempts.count(1)==1:raise urllib.error.URLError('fixture transfer')
                return real_archive(job,tok) if job['job']==1 else directory(job)/'recovered/files/fixture'
            def report(job):
                assert job['job']==2, 'empty output must never reach success checker'
                return dict(status='job_complete_raw_verified',campaign_id=p['campaign_id'],job=2,completed_matches_verified=8)
            with patch.object(controller,'HERE',here),patch.object(controller,'plan',return_value=p),patch.object(controller,'token',return_value='fixture'),patch.object(controller,'directory',side_effect=directory),patch.object(controller,'current',side_effect=current),patch.object(controller,'archive',side_effect=archive),patch.object(remote,'directory',side_effect=directory),patch.object(remote,'current',side_effect=current),patch.object(remote,'fetch_files',side_effect=fetch),patch.object(controller,'verify_job',side_effect=report),patch.object(controller,'aggregate',return_value=dict(diagnostic_matches_verified=14,performance_matches_verified=8)),patch.object(controller,'push') as push,patch.object(controller,'require_saved') as saved:
                result=controller.step()
                assert result['completed_jobs']==[2] and not push.called and not saved.called
                if kind=='network_interrupted':
                    assert result['recovery_pending_jobs']==[1] and result['active_jobs']==[1]
                    result=controller.step()
                    assert attempts==[1,2,1]
                assert result['failed_jobs']==[1] and result['active_jobs']==[]
                assert result['status']=='failed_stopped_new_starts'
                failure=read(directory(jobs[0])/'failure_report.json')
                assert failure['error_matches'] is None and failure['performance_samples_added']==0
                if kind in ('empty_error','network_interrupted','empty_complete'):
                    assert failure['api_only_archive'] and failure['archive_complete']
                    assert len(read(directory(jobs[0])/'recovered/inventory.json'))==6
                else:assert failure['inventory_sha256'] is None


def start_gate_regression():
    p=plan();jobs=copy.deepcopy(p['jobs'][:3]);p=dict(p,jobs=jobs)
    with tempfile.TemporaryDirectory() as tmp:
        here=Path(tmp)
        def directory(job):return here/job['name']
        report=dict(status='job_complete_raw_verified',campaign_id=p['campaign_id'],job=1,completed_matches_verified=2)
        save(directory(jobs[0])/'recovery_report.json',report)
        save(directory(jobs[2])/'launch/launch_report.json',dict(status='fixture'))
        with patch.object(controller,'HERE',here),patch.object(controller,'plan',return_value=p),patch.object(controller,'token',return_value='fixture'),patch.object(controller,'directory',side_effect=directory),patch.object(controller,'current',return_value=(dict(status='running'),{})),patch.object(controller,'verify_job',return_value=dict(report,altered=True)),patch.object(controller,'aggregate',return_value=dict(diagnostic_matches_verified=2,performance_matches_verified=0)),patch.object(controller,'require_saved'),patch.object(controller,'push') as push,patch.object(controller,'preflight') as preflight:
            result=controller.step()
            assert result['status']=='stopped_waiting_for_active_recovery' and result['active_jobs']==[3]
            assert not push.called and not preflight.called and (here/'stop_after_current.flag').exists()
            assert not read(directory(jobs[1])/'start_blocked.json')['POST_attempted']
            result=controller.step()
            assert result['active_jobs']==[3] and not push.called
