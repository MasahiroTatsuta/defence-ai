"""Real inheritance plus empty/error/interrupted GET and lane regression."""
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
import inheritance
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
            with patch.object(controller,'HERE',here),patch.object(controller,'plan',return_value=p),patch.object(controller,'token',return_value='fixture'),patch.object(controller,'directory',side_effect=directory),patch.object(controller,'current',side_effect=current),patch.object(controller,'archive',side_effect=archive),patch.object(remote,'directory',side_effect=directory),patch.object(remote,'current',side_effect=current),patch.object(remote,'fetch_files',side_effect=fetch),patch.object(controller,'verify_job',side_effect=report),patch.object(controller,'aggregate',return_value=dict(diagnostic_matches_verified=14,performance_matches_verified=8)),patch.object(inheritance,'validate',return_value=[]),patch.object(controller,'push') as push,patch.object(controller,'require_saved') as saved:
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


def repaired_mount_reference(p):
    from ep1_verify import equal_full,diagnostic_pair
    repair=read(HERE/'anchor_repair.json')
    old=ROOT/repair['original_anchor']['path']
    new=ROOT/repair['replacement_anchor']['path']
    assert equal_full(old,new)
    condition=p['jobs'][0]['schedule'][0]['condition_spec']
    checked=diagnostic_pair(new,new,condition,old,1)
    assert checked['fixed_A_points_verified']==['changed_Blue_H4']
    assert sha(HERE/'run_batch.py')==sha(ROOT/'experiments/2026-10-06_ep1-resumption/run_batch.py')
    source=(HERE/'run_batch.py').read_text()
    start=source.index("                anchor = EP_EXEC['anchors']")
    end=source.index('                checked = diagnostic_pair',start)
    resolver=compile(ast.parse(textwrap.dedent(source[start:end])),'run_batch#actual_cloud_anchor_resolver','exec')
    anchor=p['anchors']['1']
    with tempfile.TemporaryDirectory() as tmp:
        mount=Path(tmp)
        folder=mount/'notebooks/masahirotatsuta/defence-ai126'/anchor['source_run']
        folder.mkdir(parents=True)
        summary=new.parents[1]/'summary.json'
        (folder/'summary.json').write_text(summary.read_text())
        (folder/'matches').mkdir()
        target=folder/anchor['source_match'];target.symlink_to(new,target_is_directory=True)
        def namespace(root):return dict(EP_EXEC=p,card=dict(condition=1),Path=lambda x:root if x=='/kaggle/input' else Path(x),read=read,sha=sha)
        scope=namespace(mount);exec(resolver,scope);assert scope['local']==target
        empty=mount/'empty';empty.mkdir()
        bad_cases=[namespace(empty),dict(namespace(mount),sha=lambda f:'0'*64)]
        for bad in bad_cases:
            try:exec(resolver,bad)
            except AssertionError:pass
            else:raise AssertionError('missing or altered mounted anchor accepted')
        duplicate=mount/'duplicate';duplicate.mkdir();(duplicate/'summary.json').write_text(summary.read_text())
        try:exec(resolver,namespace(mount))
        except AssertionError:pass
        else:raise AssertionError('ambiguous mounted anchor accepted')
    assert p['jobs'][0]['kernel_inputs']==['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11','masahirotatsuta/defence-ai126']
    assert all('masahirotatsuta/defence-ai102' not in j['kernel_inputs'] for j in p['jobs'])


def main():
    p=plan();tests=[]
    inherited=inheritance.validate()
    assert [r['job'] for r in inherited]==[1,2,3,4,6]
    tests.append('14_real_diagnostics_full_rechecked_and_all_raw_provenance_pinned')
    bad=copy.deepcopy(read(HERE/'inheritance.json'));first=next(iter(bad['files']));bad['files'][first]['sha256']='0'*64
    original_read=inheritance.read
    with patch.object(inheritance,'read',side_effect=lambda f:bad if Path(f)==HERE/'inheritance.json' else original_read(f)):
        try:inheritance.validate()
        except AssertionError:pass
        else:raise AssertionError('tampered inheritance accepted')
    tests.append('inherited_evidence_tamper_rejected')
    repaired_mount_reference(p)
    tests.append('102_to126_full_raw_and_288s_equal_actual_cloud_resolver_missing_tampered_ambiguous_rejected')
    for path in HERE.glob('*.py'):ast.parse(path.read_text())
    prior=read(ROOT/'experiments/2026-10-06_ep1-retry/campaign.json')
    for n,h in prior['extra_helper_sha256'].items():assert sha(HERE/n)==h
    assert sha(HERE/'run_batch.py')==prior['runner_sha256']
    for job in p['jobs']:
        cells=codes(read(ROOT/job['notebook']));assert len(cells)==4
        for cell in cells:ast.parse(cell)
        assert cells[3]==(HERE/'run_batch.py').read_text()
    tests.append('21_notebooks_AST_and_all_NN_runtime_helpers_unchanged')
    empty_archive();tests.append('real129_empty_error_and_complete_API6_archived_never_overwritten')
    interrupted_archive();tests.append('partial_transfer_resumes_GET_only_and_completed_file_tamper_rejected')
    lane_regressions();tests.append('five_failures_recover_other_lane_stop_new_POST_and_retry_GET_only')
    completed=set();attempted=set();ordered=[]
    while len(completed)<21:
        ready=controller.ready_jobs(p,completed,[],attempted,False)
        assert 0<len(ready)<=2 and len({j['lane'] for j in ready})==len(ready)
        for job in ready:
            if job['phase']==3:assert 1 in completed
        attempted.update(j['job'] for j in ready);completed.update(j['job'] for j in ready);ordered.extend(ready)
    assert sum(j['planned_matches'] for j in ordered)==162
    assert not controller.ready_jobs(p,set(),[],{1},False)
    assert not controller.ready_jobs(p,{1},[],{1},True)
    tests.append('missing_pair_first_then_original160_max2_no_POST_repeat')
    reports=[]
    for job in p['jobs']:
        rows=[dict(card,score=0.4+(0.02+0.001*(card['seed']-26100610) if card['variant']=='EP1' else 0.)) for card in job['schedule']]
        reports.append(dict(status='job_complete_raw_verified',campaign_id=p['campaign_id'],error_matches=0,
            job=job['job'],phase=job['phase'],completed_matches_verified=len(rows),matches=rows))
    # Test statistical arithmetic separately from file hashing, using the real
    # already validated inherited report objects, not invented success counts.
    with patch.object(inheritance,'validate',return_value=inherited):
        assert aggregate([],p)['diagnostic_matches_verified']==14
        assert aggregate(reports[:-1],p)['statistics_status']=='not_evaluable'
        try:aggregate(reports[1:],p)
        except AssertionError:pass
        else:raise AssertionError('missing diagnostic selected')
        result=aggregate(reports,p);assert result['independent_confirmation_eligible'] and result['primary']=='no_candidate_selected'
        se=statistics.stdev(0.02+0.001*i for i in range(20))/math.sqrt(20)
        assert math.isclose(result['statistics']['H4']['paired_se'],se,rel_tol=1e-12)
        for r in reports:
            for row in r['matches']:row['score']=0.5+(0.0625 if row['variant']=='EP1' else 0.)
        assert not aggregate(reports,p)['independent_confirmation_eligible']
        for r in reports:
            for row in r['matches']:row['score']=0.5-(0.0625 if row['variant']=='EP1' else 0.)
        assert aggregate(reports,p)['negative2SE_flags']
    tests.append('paired20_seed_SE_incomplete_missing_diagnostic_zeroSE_deterioration')
    save(HERE/'verification.json',dict(status='passed',campaign_id=p['campaign_id'],tests=tests,test_groups=len(tests),
        actual_ASRC_Ray_torch_executed=False,new_matches_started=0,inherited_matches=14,
        implementation_sha256={f.name:sha(f) for f in HERE.glob('*.py')}))
    print('軽量検査合格:',len(tests),'群。新診断/性能はKaggle未実行。')


if __name__=='__main__':main()
