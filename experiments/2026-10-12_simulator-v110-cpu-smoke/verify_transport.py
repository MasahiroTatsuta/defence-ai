"""送信1回制限と資格情報の非保存、保存CPU設定の拒否条件をfixtureで検査。"""
import copy
import io
import tempfile
from unittest.mock import patch
import remote


def main():
    with tempfile.TemporaryDirectory() as folder:
        dest = remote.Path(folder)
        calls = []
        def response(request, **kwargs):
            calls.append(request)
            return io.BytesIO(b'{"token":"fixture-upload-token","createUrl":"https://storage.googleapis.com/fixture?secret=fixture"}')
        with patch.object(remote, 'HERE', dest), patch.object(remote.urllib.request, 'urlopen', side_effect=response):
            result = remote.once('upload', {'type': 'dataset', 'name': 'fixture.zip'}, 'fixture-api-key')
            assert result['token'] == 'fixture-upload-token' and len(calls) == 1
            try: remote.once('upload', {}, 'fixture-api-key')
            except FileExistsError: pass
            else: raise AssertionError('POST retransmitted')
            assert len(calls) == 1
            for p in dest.rglob('*'):
                if p.is_file():
                    text = p.read_text()
                    assert 'fixture-api-key' not in text and 'fixture-upload-token' not in text and 'secret=fixture' not in text
    meta = dict(isPrivate=True, enableGpu=False, enableTpu=False, enableInternet=False,
        language='python', kernelType='notebook', kernelDataSources=[remote.OWNER+'/defence-ai4'],
        datasetDataSources=[remote.OWNER+'/'+remote.DATASET], competitionDataSources=[], modelDataSources=[],
        currentVersionNumber=1, dockerImage=remote.spec()['docker_image'])
    remote.settings(meta)
    for key, value in [('isPrivate',False),('enableGpu',True),('enableInternet',True),
                       ('kernelDataSources',[]),('datasetDataSources',[]),('currentVersionNumber',2),('dockerImage','latest')]:
        wrong = copy.deepcopy(meta); wrong[key] = value
        try: remote.settings(wrong)
        except AssertionError: pass
        else: raise AssertionError('saved metadata mismatch accepted: '+key)
    print('PASS: single POST guard, credential-free artifacts, seven mismatched saved settings rejected; external operations = 0')


if __name__ == '__main__': main()
