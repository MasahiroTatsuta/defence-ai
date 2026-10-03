"""コピーされた目録と、本来の未展開CPU環境bundleを区別する。"""
import json
from pathlib import Path

from artifacts import find_inputs


def select_runtime_bundle(root, spec):
    candidates, inspected = [], []
    for manifest in find_inputs(root, 'bundle_manifest.json'):
        directory = manifest.parent
        try:
            metadata = json.loads(manifest.read_text())
        except (ValueError, OSError):
            inspected.append(dict(path=str(directory), reason='unreadable_manifest'))
            continue
        if (metadata.get('status') != 'ready_for_offline_check'
                or metadata.get('zip_sha256') != spec['zip_sha256']
                or metadata.get('source_run') != spec['source_run']
                or metadata.get('files') != spec['bundle_files']):
            reason = 'manifest_mismatch'
        elif not (directory/'runtime.tar.gz').is_file():
            reason = 'runtime_archive_missing'
        elif not (directory/spec['zip_name']).is_file():
            reason = 'submission_zip_missing'
        elif any((directory/'payload/eval'/name).exists() for name in ('SubmissionAgent', 'CpuCheckpoint')):
            reason = 'already_contains_agent'
        else:
            reason = 'eligible'
            candidates.append((directory, metadata))
        inspected.append(dict(path=str(directory), reason=reason))
    # 検索順に依存して先頭を選ばない。内容SHAは既存のコピー前検査、
    # runtime.tar.gzのSHAはrestore_runtimeの子プロセスが検査する。
    if len(candidates) != 1:
        raise ValueError('CPU準備環境を一意に選べません。defence-ai4保存版2 Outputを確認してください。'
                         + json.dumps(inspected, ensure_ascii=False))
    directory, metadata = candidates[0]
    return directory, metadata, inspected
