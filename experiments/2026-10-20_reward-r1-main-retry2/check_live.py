"""起動せずにlive quota/image/Input/所有実行状態を確認する。"""
import json
import socket
import shutil
import sys
import urllib.parse
from common import HERE, ROOT, read, save, sha, stamp, verified_tls
from contract import budget, require_prior_jobs_terminal

SMOKE = ROOT / 'experiments/2026-10-20_reward-r1-smoke-retry4'
BASELINE = ROOT / 'experiments/2026-10-19_reward-r1-smoke/job01/preflight/quota.json'


def prior_jobs(credential, snapshot):
    from fetch_kernel import API, get
    statuses = {}
    for folder in sorted((ROOT/'experiments').glob('*reward-r1*')):
        job = folder/'job01'
        if not (job/'post_once.lock').exists():
            continue
        execution = read(job/'execution.json')
        slug = execution['slug']
        if not slug.startswith('defence-ai') or not slug[len('defence-ai'):].isdigit():
            raise ValueError('unexpected prior execution identity')
        query = urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=slug))
        statuses[slug] = get(API+'/kernels/status?'+query,credential)
    save(snapshot/'prior-r1-statuses.json',statuses)
    require_prior_jobs_terminal(statuses)
    return statuses


def check():
    if (HERE/'job01/execution.json').exists():
        raise ValueError('allocated job is frozen; use status/recover instead of rebuilding readiness')
    verified_tls()
    socket.setdefaulttimeout(40)
    sys.path.insert(0, str(ROOT / 'kaggle_nb'))
    from fetch_kernel import API, get, token
    from audit import verify_prior_local
    prior = verify_prior_local()
    credential = token()
    quota = get(API + '/kernels/quota', credential)
    snap = HERE / 'live_check'
    save(snap / 'quota.json', quota)
    previous = prior_jobs(credential,snap)
    allocation = budget(read(BASELINE), quota)
    free_bytes = shutil.disk_usage(ROOT).free
    if free_bytes < 12*1024**3:
        raise ValueError('insufficient local recovery space: need 12GiB including reserve')
    actual = {}
    for slug in ('defence-ai7', 'defence-ai270', 'defence-ai291'):
        query = urllib.parse.urlencode(dict(user_name='masahirotatsuta', kernel_slug=slug))
        pulled = get(API + '/kernels/pull?' + query, credential)
        status = get(API + '/kernels/status?' + query, credential)
        save(snap / (slug + '.json'), dict(metadata=pulled['metadata'], status=status))
        actual[slug] = pulled['metadata']
        expected_version = 2 if slug == 'defence-ai7' else 1
        if actual[slug]['currentVersionNumber'] != expected_version or status['status'] != 'complete':
            raise ValueError('live fixed Input/reference not complete or changed')
        if slug != 'defence-ai7' and actual[slug]['isPrivate'] is not True:
            raise ValueError('fixed Input privacy changed')
        if slug == 'defence-ai291':
            archived = read(SMOKE / 'job01/recovered/notebook.ipynb')
            from recover import codes
            if codes(json.loads(pulled['blob']['source'])) != codes(archived):
                raise ValueError('live recovered smoke source changed')
    base = actual['defence-ai7']
    if base['dockerImage'] != prior['gpu_image'] or base['machineShape'] != 'NvidiaTeslaT4' or base['enableGpu'] is not True:
        raise ValueError('fixed GPU image/T4 changed')
    status = get(API + '/datasets/status/masahirotatsuta/asrc-simulator-v110-20261012', credential)
    save(snap / 'dataset-status.json', status)
    if (status if isinstance(status, str) else status.get('status')) != 'ready':
        raise ValueError('distribution Dataset not ready')
    # Datasetの版/非公開も所有一覧から確認する。URL認証情報は保存しない。
    from launch import listing
    datasets = listing('datasets', credential, snap)
    target, = [r for r in datasets if r['ref'] == 'masahirotatsuta/asrc-simulator-v110-20261012']
    if target['currentVersionNumber'] != 1 or not target['isPrivate']:
        raise ValueError('distribution version/privacy changed')
    report = dict(status='read_only_live_checks_passed', checked_at=stamp(), gpu_budget=allocation,
                  quota_sha256=sha(snap / 'quota.json'), baseline_sha256=sha(BASELINE),
                  local_free_bytes=free_bytes, required_local_free_bytes=12*1024**3,
                  prior_r1_jobs_terminal=previous,
                  prior_gate_sha256=sha(SMOKE / 'job01/recovery_report.json'),
                  main_started=False, api_posts=0)
    save(HERE / 'live_readiness.json', report)
    print(report['status'], 'remaining seconds', allocation['execution_budget_seconds'])
    return report


if __name__ == '__main__':
    check()
