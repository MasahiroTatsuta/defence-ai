# 今回実行する準備用Notebook（Internet On）

固定Learner-50の提出候補ZIPと、Internet Offでの8戦検査の再現手順。
**2026-09-24回収完了**: defence-ai5保存版2は8戦エラー0、20分33秒。保存版CPU・Internet Offを照合済み。
行動最大2.539秒、最大RSS0.937 GiB、実ZIP/重み/ソースのhash一致。準備・検査とも再実行は不要。
候補ZIPはKaggleオフライン動作確認済み・未提出。既知依存不整合2件と公式環境確認は残る。
BenchMark3勝1分・H4は4敗。性能追試と合算せず、次の候補は敗戦診断と提出条件の最終整理。H4は保持する。
以下は実行済み構成の再現用。新しい実験を自動開始する手順ではない。

## 1. 完了済みの準備用Notebook（再現手順）

`submission_runtime_prepare.ipynb` を**新しいNotebook（例: defence-ai4）**にインポート。
CPU、Internet **On**。次のInputを追加して **Save & Run All**。

- `masahirotatsuta/asrc-simulator-dist`
- `masahirotatsuta/defence-ai3` 保存版2のOutput（160戦追試）

固定ソースとLearner-50をhash照合してZIPを再生成する。ローカルの候補ZIPと同じSHA256になる。
指定版の実行環境を構築・検査し、`submission_runtime_bundle` に環境アーカイブとZIPを保存する。
保存版2の準備実測は18分24秒、環境アーカイブ約3.34GB。全体3時間上限。
`summary.json` の `status=bundle_ready` を確認して次へ進む。
GPU・GitHub Secret・pushは不要。これはオフライン検査の成功を意味しない。

## 2. 完了済みのオフライン検査（再現手順）

`submission_offline_check.ipynb` を**別の新しいNotebook（例: defence-ai5）**へインポート。
CPU、Internet **Off**。Inputは**masahirotatsuta/defence-ai4 保存版2のOutputだけ**。新規Save & Run All。
Online/Offlineで同じNotebookを使わない（自分のOutputをInputへ接続する構成を避ける）。

Kaggle既存Python 3.10・OS等の指紋一致とアーカイブhashを確認し、保存した環境を/tmpへ復元する。
検査側ではpip install・ネット経由のダウンロードは行わない。
実際のZIPだけから `SubmissionAgent` を展開し、BenchMark/H4×赤青各2、計8戦。
最初の1戦が失敗したら停止する。1戦10分・全体3時間、毎戦保存。保存版2では環境復元を含め全体20分33秒。
行動3秒、最大RSS7.5 GiB、CPU affinity最大4、ZIP 64MB未満を検査する。
検査中のソース・重み改変やランダム重みへの代替は許容しない。

8戦完走時の状態は `passed_pending_metadata_verification`。
回収時に保存版metadataのInternet **Off**・CPU、ZIP/重み/コードのhash、全結果を再照合して確定する。
接続先2つへの到達失敗だけでオフライン確認済みとは扱わない。

## 指定ライブラリと残る制約

TensorFlow 2.13.0、torch 2.7.0+cpu、pandas 2.1.4、scikit-learn 1.6.1、lightgbm 4.5.0、
timeout-decorator 0.5.0、opencv-python-headless 4.11.0.86、Python 3.10を検査する。
Agent・重み・numpy 1.26.4・Ray 2.46.0は追試から維持する。

指定版のTensorFlowとtorchはtyping-extensionsの依存条件が矛盾する。
またTensorFlowのnumpy上限1.24.3と、追試で使用した1.26.4も一致しない。
typing-extensions 4.15.0/protobuf 4.25.8を固定し、**この2件だけのpip check不整合を明記**する。
それ以外の不整合は停止。全指定版のimportとTensorFlow/torchの簡単な演算を実行する。
defence-ai5保存版2でこの併存環境のimport・演算・Internet Off復元・8戦を確認済み。
主催評価イメージそのものとの一致や、公式投稿での完走は別途確認が必要。

提出候補ZIPは追試の11ファイルに、`agent_config.json`と同内容の`config.json`を追加した計12ファイル。
必須4関数、相対import先、モデル構造と重みを同梱し、zip直下に配置する。
重み本体やZIPはGit対象外。生成済みZIPはsubmissionsとDesktopに保存する。

## セル1

```python
import hashlib, json, os, shutil, sys, time, uuid
from pathlib import Path
from datetime import datetime, timezone
STARTED = time.monotonic()
DEADLINE = STARTED+3*3600
OUT = Path('/kaggle/working')/('submission_bundle_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6])
OUT.mkdir()
HELPERS = OUT/'helpers'
HELPERS.mkdir()
SPEC = {'source_run': 'cpu_confirmation_20260922T170812Z_17c5d3', 'source_tree_sha256': '21f421cdd5edff4723681d087d47291463401922b2a48f655a9f7d2dda60820d', 'source_files': {'setup.sh': 'cb1a99d6966e9c530875e85c4a04ce27e742da97aca5a2bef64342cfc260757a', 'requirements.txt': '0c8674efc40fd7439a11eee302a24bbf0fbdcf94444681d47735ae2113e623f4', 'eval/validate.py': '9983374a3b646c5e97e2c4a3a9e65f7085589307eb32688c4d8d25414bd9db62', 'eval/CpuCheckpoint/agent_config.json': '047306cd4e93f157203fa7c52b6542bb3116e495c63335b624ab70f520573c0f', 'eval/CpuCheckpoint/args.json': 'ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356', 'eval/CpuCheckpoint/GenericTorchModelUtil.py': 'e4af2c3704954828834242b24f86748acc0508e0921506c0a5163b2e20f491c7', 'eval/CpuCheckpoint/checkpoint.json': 'b55fb61f20f0050e95e9e14619e19194c596a54fe05f6559d7fd4c0042d574a5', 'eval/CpuCheckpoint/__init__.py': '6fac549e282ad77c61a1ececed9e1ef5de6d433c04410a5dbaf4ef6691f31b53', 'eval/CpuCheckpoint/R8ContestPyAgentSample01.py': 'e064fcd0fb70100b2b2ed7671fa53547baa0c3b697a61457a1c30d2385c0d745', 'eval/CpuCheckpoint/PyVirtualSimulatorSample.py': 'e6f3c6ddb490168ab81493745fcb0ad3e527f40db84c188cb026fed2ae40310c', 'eval/CpuCheckpoint/SetTransformer.py': '522d8d2933a8d7caf51f8e1f54e7c6e7930c0d8635ff22aa0feb128ea82ca30a', 'eval/CpuCheckpoint/model_config.json': '50fca2cbaba95e9417005ec07089e5f691cfa7938db9a61b5d3487c0777f872c', 'eval/CpuCheckpoint/R8ContestTorchNNSampleForHandyRL.py': '64df56b1babbd3bd0126af1382a8981ff76287ab4c8c6cee50970362ac1d6be1', 'eval/H4/args.json': '22ca17d2d2f9f44e52f96ca9f40a32d1d60b647eadb504a1a2a54eddea7ced07', 'eval/H4/baseline_policy.py': '9adcb498fe24f3914be65472f6b623d721f48fed3ffa1a3bdf6a05fe695ab2e7', 'eval/H4/config.json': '7ae285da505f6dc5ffb1b06b0d06043d76a45a74d472fa575b46743c3136edc3', 'eval/H4/__init__.py': '042a57daab944b3859a05ee86f79b38d51e4dd7bb1a20a8e51e529953c9b30b7', 'eval/H4/agent.py': '58b3a56f7911b424f5842cca0b9c5eccf46040676076ab1758f23bc76b20d7c5', 'eval/Agents/BenchMark/args.json': 'e0968d07d33b0e7384fba7eacf021c4fac42ff30b6ac55e83b85230415532b11', 'eval/Agents/BenchMark/config.json': 'e06e107df3297f7e68b3a0a96339c4ffe2bf0a662e52dd10c9d4237c8d88d52c', 'eval/Agents/BenchMark/__init__.py': 'e04d9261ab137c01c171dc090c871b1ccbdb102475be658e3c943b1930b6fe31', 'eval/common/R8_contest_open_mission_config.json': 'e0ea4fe466ecf046b0fb5f277448492b91695bbea4afcf45d47c8dc96cc8087a', 'eval/common/R8_contest_open_asset_placeholder.json': '34fbd2fd2e7684fbc504312a30dc9d5e559c2796efd85c2c4e2123ea6077e6c9', 'eval/common/R8_contest_youth_asset_placeholder.json': 'ba3c0ce69e1c891e235ae3125c481012a051fd41745f1d32a788bda2f2357cce', 'eval/common/R8_contest_youth_mission_config.json': '8bb64bf0cc1a4faa2194ba80d9c33942a9fe54cdd7c288808f4c916e684459f0', 'eval/src/validator.py': 'b5a5ac534d3402a14593040a00854d6bbecdc68738f81186c17604b194758e1e', 'eval/src/fight.py': '092c6e3df38ed42b4fc2eb0e490db6c8e8c961c3ac0a3f440f0631c17b482b34', 'eval/src/utils.py': '132ed8618b60b6e0a166eab3d90cdc3fa5108f515c5ce61d02d6f435fa69416c', 'helpers/check_environment.py': '9aad0a9f16695d71d5f81a32d14dcfbcf0f470f0d7793a6b3b31df03b3dcc0bd', 'helpers/find_distribution.py': 'd5a666872758acde4b261ae617e70fa57c5ea04e78e9d4e0079d9420fbe17b57', 'helpers/runtime.py': '0c0ab718afc4ed204fe3fc42ab4b0fff5d30cddaa7160e5b51d4efb7f9fb7db1', 'helpers/validate_instrumented.py': 'a2c9ddbc1d01f18c40c22a7c0e77f3c7784e4bcc57a1bf6781a541882679f5c2', 'helpers/check_result.py': '5c113d3fd355c7fb247e0176e35b21b426caa48db6a5c93bad395e5716746359', 'helpers/analyze_confirmation.py': 'c48e5fbf2312978308145e38f3e5e8417087e0e144d4b03377fe4d1d841ac255'}, 'base_files': {'setup.sh': 'cb1a99d6966e9c530875e85c4a04ce27e742da97aca5a2bef64342cfc260757a', 'requirements.txt': '0c8674efc40fd7439a11eee302a24bbf0fbdcf94444681d47735ae2113e623f4', 'eval/validate.py': '9983374a3b646c5e97e2c4a3a9e65f7085589307eb32688c4d8d25414bd9db62', 'eval/H4/args.json': '22ca17d2d2f9f44e52f96ca9f40a32d1d60b647eadb504a1a2a54eddea7ced07', 'eval/H4/baseline_policy.py': '9adcb498fe24f3914be65472f6b623d721f48fed3ffa1a3bdf6a05fe695ab2e7', 'eval/H4/config.json': '7ae285da505f6dc5ffb1b06b0d06043d76a45a74d472fa575b46743c3136edc3', 'eval/H4/__init__.py': '042a57daab944b3859a05ee86f79b38d51e4dd7bb1a20a8e51e529953c9b30b7', 'eval/H4/agent.py': '58b3a56f7911b424f5842cca0b9c5eccf46040676076ab1758f23bc76b20d7c5', 'eval/Agents/BenchMark/args.json': 'e0968d07d33b0e7384fba7eacf021c4fac42ff30b6ac55e83b85230415532b11', 'eval/Agents/BenchMark/config.json': 'e06e107df3297f7e68b3a0a96339c4ffe2bf0a662e52dd10c9d4237c8d88d52c', 'eval/Agents/BenchMark/__init__.py': 'e04d9261ab137c01c171dc090c871b1ccbdb102475be658e3c943b1930b6fe31', 'eval/common/R8_contest_open_mission_config.json': 'e0ea4fe466ecf046b0fb5f277448492b91695bbea4afcf45d47c8dc96cc8087a', 'eval/common/R8_contest_open_asset_placeholder.json': '34fbd2fd2e7684fbc504312a30dc9d5e559c2796efd85c2c4e2123ea6077e6c9', 'eval/common/R8_contest_youth_asset_placeholder.json': 'ba3c0ce69e1c891e235ae3125c481012a051fd41745f1d32a788bda2f2357cce', 'eval/common/R8_contest_youth_mission_config.json': '8bb64bf0cc1a4faa2194ba80d9c33942a9fe54cdd7c288808f4c916e684459f0', 'eval/src/validator.py': 'b5a5ac534d3402a14593040a00854d6bbecdc68738f81186c17604b194758e1e', 'eval/src/fight.py': '092c6e3df38ed42b4fc2eb0e490db6c8e8c961c3ac0a3f440f0631c17b482b34', 'eval/src/utils.py': '132ed8618b60b6e0a166eab3d90cdc3fa5108f515c5ce61d02d6f435fa69416c'}, 'wheel_sha256': {'asrcaisim1-2.0.1-py3-none-any.whl': '10a9b4ded182c40294a2d7a98f124d8bca623c882eae3adf3231f5af77edacfb', 'basicagentutility-1.0.1-py3-none-any.whl': 'c3d07ce8e731138da43f77a6f912e5353879ed6a0349e795416a47591ed0a61c', 'basicairtoaircombatmodels01-1.0.1-py3-none-any.whl': '903a387fb928fc0b92291e48f0a450617542d78b737561c4affd9090eabc1c5b', 'handyrlutility-1.0.0-py3-none-any.whl': '6ac3dd64ff475df336ac0f72ef7d41c152b449d1213dafc2f9a1a4705070c9b8', 'matchmaker-1.0.0-py3-none-any.whl': '5ad549d69b6567c08f3ef7fcd92f24b5b81a5884b2886426fb4b8407a5aa88d7', 'r8_contest_models-1.0.0-py3-none-any.whl': '5e527b90eb4ab49db72ce1460584280a9a64d0b74dc071c6974df56ca2bac5cd', 'rayutility-1.0.0-py3-none-any.whl': '5d59210f200ec931c1f6190de8305b14b3d93dcbbed6ff8beb1c405e4912f0a3', 'supervised-1.0.0-py3-none-any.whl': 'd17e7247a90e69e514f6d74512fe351f5e5fd2de5735edc547c2a6103199e35e', 'torch_truncnorm-1.0.0-py3-none-any.whl': '42337defff19e18a7bc383f0e393cc23d4d28702b461088a3d533f303ae6915f'}, 'agent_files': {'agent_config.json': '047306cd4e93f157203fa7c52b6542bb3116e495c63335b624ab70f520573c0f', 'args.json': 'ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356', 'GenericTorchModelUtil.py': 'e4af2c3704954828834242b24f86748acc0508e0921506c0a5163b2e20f491c7', 'checkpoint.json': 'b55fb61f20f0050e95e9e14619e19194c596a54fe05f6559d7fd4c0042d574a5', '__init__.py': '6fac549e282ad77c61a1ececed9e1ef5de6d433c04410a5dbaf4ef6691f31b53', 'R8ContestPyAgentSample01.py': 'e064fcd0fb70100b2b2ed7671fa53547baa0c3b697a61457a1c30d2385c0d745', 'PyVirtualSimulatorSample.py': 'e6f3c6ddb490168ab81493745fcb0ad3e527f40db84c188cb026fed2ae40310c', 'SetTransformer.py': '522d8d2933a8d7caf51f8e1f54e7c6e7930c0d8635ff22aa0feb128ea82ca30a', 'model_config.json': '50fca2cbaba95e9417005ec07089e5f691cfa7938db9a61b5d3487c0777f872c', 'R8ContestTorchNNSampleForHandyRL.py': '64df56b1babbd3bd0126af1382a8981ff76287ab4c8c6cee50970362ac1d6be1', 'model.pth': '0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d', 'config.json': '047306cd4e93f157203fa7c52b6542bb3116e495c63335b624ab70f520573c0f'}, 'zip_name': 'learner50_20260923_candidate.zip', 'zip_sha256': 'a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54', 'zip_bytes': 4536157, 'bundle_files': {'payload/setup.sh': 'cb1a99d6966e9c530875e85c4a04ce27e742da97aca5a2bef64342cfc260757a', 'payload/requirements.txt': '0c8674efc40fd7439a11eee302a24bbf0fbdcf94444681d47735ae2113e623f4', 'payload/eval/validate.py': '9983374a3b646c5e97e2c4a3a9e65f7085589307eb32688c4d8d25414bd9db62', 'payload/eval/H4/args.json': '22ca17d2d2f9f44e52f96ca9f40a32d1d60b647eadb504a1a2a54eddea7ced07', 'payload/eval/H4/baseline_policy.py': '9adcb498fe24f3914be65472f6b623d721f48fed3ffa1a3bdf6a05fe695ab2e7', 'payload/eval/H4/config.json': '7ae285da505f6dc5ffb1b06b0d06043d76a45a74d472fa575b46743c3136edc3', 'payload/eval/H4/__init__.py': '042a57daab944b3859a05ee86f79b38d51e4dd7bb1a20a8e51e529953c9b30b7', 'payload/eval/H4/agent.py': '58b3a56f7911b424f5842cca0b9c5eccf46040676076ab1758f23bc76b20d7c5', 'payload/eval/Agents/BenchMark/args.json': 'e0968d07d33b0e7384fba7eacf021c4fac42ff30b6ac55e83b85230415532b11', 'payload/eval/Agents/BenchMark/config.json': 'e06e107df3297f7e68b3a0a96339c4ffe2bf0a662e52dd10c9d4237c8d88d52c', 'payload/eval/Agents/BenchMark/__init__.py': 'e04d9261ab137c01c171dc090c871b1ccbdb102475be658e3c943b1930b6fe31', 'payload/eval/common/R8_contest_open_mission_config.json': 'e0ea4fe466ecf046b0fb5f277448492b91695bbea4afcf45d47c8dc96cc8087a', 'payload/eval/common/R8_contest_open_asset_placeholder.json': '34fbd2fd2e7684fbc504312a30dc9d5e559c2796efd85c2c4e2123ea6077e6c9', 'payload/eval/common/R8_contest_youth_asset_placeholder.json': 'ba3c0ce69e1c891e235ae3125c481012a051fd41745f1d32a788bda2f2357cce', 'payload/eval/common/R8_contest_youth_mission_config.json': '8bb64bf0cc1a4faa2194ba80d9c33942a9fe54cdd7c288808f4c916e684459f0', 'payload/eval/src/validator.py': 'b5a5ac534d3402a14593040a00854d6bbecdc68738f81186c17604b194758e1e', 'payload/eval/src/fight.py': '092c6e3df38ed42b4fc2eb0e490db6c8e8c961c3ac0a3f440f0631c17b482b34', 'payload/eval/src/utils.py': '132ed8618b60b6e0a166eab3d90cdc3fa5108f515c5ce61d02d6f435fa69416c', 'helpers/artifacts.py': '0a1f3962e15ca6bec24835c36510db115edbf1da4209412514e9bec89c6a2134', 'helpers/check_runtime.py': '0dfcfaf0e691991a4b5f1b6e7e1db0b89c3608993a77810631da89c534fe14ad', 'helpers/pack_runtime.py': '0467dee817703cd2ee97ed53f773c80bdf3f07a543fba2e8c7d80b545de031e9', 'helpers/restore_runtime.py': '3008eec895794a289c0b4477eeab098d51c1b2bd685b26c27364ec64a417de3b', 'helpers/runtime.py': '0c0ab718afc4ed204fe3fc42ab4b0fff5d30cddaa7160e5b51d4efb7f9fb7db1', 'helpers/find_distribution.py': 'd5a666872758acde4b261ae617e70fa57c5ea04e78e9d4e0079d9420fbe17b57', 'helpers/validate_instrumented.py': 'a2c9ddbc1d01f18c40c22a7c0e77f3c7784e4bcc57a1bf6781a541882679f5c2', 'helpers/check_result.py': '5c113d3fd355c7fb247e0176e35b21b426caa48db6a5c93bad395e5716746359'}}
HELPER_FILES = {'artifacts.py': '"""ZIPの再現可能な生成と、オフライン環境アーカイブの検査。標準ライブラリのみ。"""\nimport hashlib\nimport json\nimport os\nfrom pathlib import Path, PurePosixPath\nimport platform\nimport posixpath\nimport shutil\nimport socket\nimport tarfile\nimport zipfile\n\nVENV = Path(\'/tmp/defence_submission_venv310\')\nZIP_NAME = \'learner50_20260923_candidate.zip\'\n\n\ndef sha(path):\n    h = hashlib.sha256()\n    with Path(path).open(\'rb\') as f:\n        for chunk in iter(lambda: f.read(1024*1024), b\'\'):\n            h.update(chunk)\n    return h.hexdigest()\n\n\ndef read(path):\n    return json.loads(Path(path).read_text())\n\n\ndef find_inputs(root, filename):\n    seen = set()\n    for directory, dirs, names in os.walk(root, followlinks=True):\n        info = os.stat(directory)\n        key = (info.st_dev, info.st_ino)\n        if key in seen:\n            dirs[:] = []\n            continue\n        seen.add(key)\n        if filename in names:\n            yield Path(directory)/filename\n\n\ndef make_zip(agent, hashes, destination):\n    destination = Path(destination)\n    destination.parent.mkdir(parents=True, exist_ok=True)\n    with zipfile.ZipFile(destination, \'w\', compression=zipfile.ZIP_STORED) as archive:\n        for name, expected in sorted(hashes.items()):\n            assert Path(name).name == name and name not in (\'.\', \'..\')\n            path = Path(agent)/(\'agent_config.json\' if name == \'config.json\' else name)\n            assert sha(path) == expected, name\n            info = zipfile.ZipInfo(name, date_time=(2026, 9, 23, 0, 0, 0))\n            info.create_system = 3\n            info.external_attr = 0o100644 << 16\n            archive.writestr(info, path.read_bytes())\n    check_zip(destination, hashes)\n\n\ndef check_zip(path, hashes, expected_zip=None):\n    path = Path(path)\n    assert path.stat().st_size < 64_000_000\n    if expected_zip:\n        assert sha(path) == expected_zip, \'ZIP hash mismatch\'\n    with zipfile.ZipFile(path) as archive:\n        names = archive.namelist()\n        assert len(names) == len(set(names)) and set(names) == set(hashes)\n        for entry in archive.infolist():\n            assert \'/\' not in entry.filename and \'\\\\\' not in entry.filename\n            assert entry.file_size < 64_000_000\n            assert (entry.external_attr >> 16) & 0o170000 == 0o100000\n            assert hashlib.sha256(archive.read(entry)).hexdigest() == hashes[entry.filename]\n\n\ndef extract_zip(path, destination, hashes, expected_zip):\n    check_zip(path, hashes, expected_zip)\n    destination = Path(destination)\n    destination.mkdir(parents=True)  # 既存Agentへの上書き禁止。\n    with zipfile.ZipFile(path) as archive:\n        archive.extractall(destination)\n\n\ndef system_fingerprint():\n    return dict(python310_sha256=sha(\'/usr/bin/python3.10\'), machine=platform.machine(),\n                libc=list(platform.libc_ver()), os_release_sha256=sha(\'/etc/os-release\'))\n\n\ndef pack_runtime(destination):\n    assert VENV.is_dir()\n    with tarfile.open(destination, \'w:gz\', dereference=False) as archive:\n        for path in [VENV]+sorted(VENV.rglob(\'*\')):\n            name = str(path.relative_to(VENV.parent))\n            # virtualenvのシステムPythonへのリンクだけは実体にする。\n            if path.is_symlink() and not path.resolve().is_relative_to(VENV.resolve()):\n                assert path.parent == VENV/\'bin\' and path.resolve() == Path(\'/usr/bin/python3.10\').resolve()\n                info = tarfile.TarInfo(name)\n                info.size = path.stat().st_size\n                info.mode = 0o755\n                with path.open(\'rb\') as stream:\n                    archive.addfile(info, stream)\n            elif path.is_symlink():\n                info = tarfile.TarInfo(name)\n                info.type = tarfile.SYMTYPE\n                info.linkname = os.path.relpath(path.resolve(), path.parent.resolve())\n                archive.addfile(info)\n            else:\n                archive.add(path, arcname=name, recursive=False)\n\n\ndef unpack_runtime(path, expected_sha, expected_system):\n    assert sha(path) == expected_sha\n    assert system_fingerprint() == expected_system, \'Kaggle base image changed; rebuild the runtime bundle\'\n    assert not VENV.exists(), \'Fresh session required; runtime directory already exists\'\n    with tarfile.open(path, \'r:gz\') as archive:\n        members = archive.getmembers()\n        assert len({m.name for m in members}) == len(members)\n        for member in members:\n            name = PurePosixPath(member.name)\n            assert not name.is_absolute() and \'..\' not in name.parts and name.parts[0] == VENV.name\n            assert member.isfile() or member.isdir() or member.issym() or member.islnk()\n            if member.issym() or member.islnk():\n                assert not PurePosixPath(member.linkname).is_absolute()\n                target = posixpath.normpath(posixpath.join(str(name.parent), member.linkname)\n                    if member.issym() else member.linkname)\n                assert PurePosixPath(target).parts[0] == VENV.name\n        archive.extractall(VENV.parent, filter=\'data\')\n    assert (VENV/\'bin/python\').is_file()\n\n\ndef probe_offline():\n    probes = []\n    for address in (\'1.1.1.1\', \'8.8.8.8\'):\n        try:\n            with socket.create_connection((address, 443), timeout=3):\n                pass\n        except OSError as exc:\n            probes.append(dict(address=address, reachable=False, error=type(exc).__name__))\n        else:\n            probes.append(dict(address=address, reachable=True))\n    assert not any(p[\'reachable\'] for p in probes), \'Internet is reachable. Set Internet Off and Save & Run All.\'\n    # 到達失敗だけでOffとは断定しない。回収時に保存版metadata.enableInternet=Falseを照合する。\n    return dict(probes=probes, requires_saved_metadata_internet_off=True)\n', 'check_runtime.py': '"""指定版の実importと必須4関数を検査。既知の依存metadata矛盾は明示して保存。"""\nimport importlib\nfrom importlib.metadata import version\nimport json\nfrom pathlib import Path\nimport re\nimport subprocess\nimport sys\n\n\ndef check_dependencies():\n    checked = subprocess.run([sys.executable, \'-m\', \'pip\', \'check\'], capture_output=True, text=True, timeout=120)\n    lines = [line for line in checked.stdout.splitlines() if line]\n    allowed = [r\'tensorflow 2\\.13\\.0 has requirement numpy.*but you have numpy 1\\.26\\.4\\.\',\n               r\'tensorflow 2\\.13\\.0 has requirement typing-extensions.*but you have typing-extensions 4\\.15\\.0\\.\']\n    assert checked.returncode == 1 and len(lines) == 2 and not checked.stderr.strip(), checked.stdout+checked.stderr\n    assert all(sum(bool(re.fullmatch(pattern, line)) for line in lines) == 1 for pattern in allowed), lines\n    return lines\n\n\ndef main():\n    assert sys.version_info[:2] == (3, 10)\n    expected = {\'tensorflow\': \'2.13.0\', \'torch\': \'2.7.0+cpu\', \'ray\': \'2.46.0\', \'numpy\': \'1.26.4\',\n                \'pandas\': \'2.1.4\', \'scikit-learn\': \'1.6.1\', \'lightgbm\': \'4.5.0\',\n                \'timeout-decorator\': \'0.5.0\', \'opencv-python-headless\': \'4.11.0.86\',\n                \'protobuf\': \'4.25.8\', \'typing-extensions\': \'4.15.0\'}\n    versions = {key: version(key) for key in expected}\n    assert versions == expected, versions\n    lines = check_dependencies()\n    import tensorflow as tf\n    import torch\n    import ASRCAISim1\n    import pandas\n    import sklearn\n    import lightgbm\n    import matplotlib\n    import cv2\n    import timeout_decorator\n    assert matplotlib.get_backend().lower() == \'agg\'\n    assert not torch.cuda.is_available() and not tf.config.list_physical_devices(\'GPU\')\n    assert tf.reduce_sum(tf.constant([1.0, 2.0])).numpy() == 3.0\n    assert torch.tensor([1.0, 2.0]).sum().item() == 3.0\n    agent = importlib.import_module(\'SubmissionAgent\')\n    for name in (\'getUserAgentClass\', \'getUserAgentModelConfig\', \'isUserAgentSingleAsset\', \'getUserPolicy\'):\n        assert callable(getattr(agent, name))\n    assert agent.isUserAgentSingleAsset({})\n    assert agent.getUserAgentClass({}).__name__ == \'R8ContestPyAgentSample01\'\n    assert agent.getUserAgentModelConfig({}) == json.loads((Path(agent.__file__).parent/\'config.json\').read_text())\n    policy = agent.getUserPolicy({})\n    assert policy.model_config[\'use_lstm\'] and policy.model is None\n    Path(sys.argv[1]).write_text(json.dumps(dict(status=\'passed_with_known_metadata_conflicts\', versions=versions,\n        cuda_visible=False, matplotlib_backend=matplotlib.get_backend(), known_dependency_conflicts=lines,\n        note=\'指定版importと4関数を確認。strict重みロードと実行時間は対戦時に検査。\'), indent=2)+\'\\n\')\n\n\nif __name__ == \'__main__\':\n    main()\n', 'pack_runtime.py': '"""大きい圧縮処理をNotebookの時間監視下の子プロセスで行う。"""\nfrom pathlib import Path\nimport sys\nfrom artifacts import pack_runtime\n\nif __name__ == \'__main__\':\n    pack_runtime(Path(sys.argv[1]))\n', 'restore_runtime.py': '"""復元も時間監視下の子プロセスで行う。ホストPython・標準ライブラリのみ。"""\nimport sys\nfrom artifacts import read, unpack_runtime\n\nif __name__ == \'__main__\':\n    manifest = read(sys.argv[2])\n    unpack_runtime(sys.argv[1], manifest[\'runtime_sha256\'], manifest[\'system\'])\n', 'runtime.py': '"""Notebookホストから子孫を監視して実行する。Rayの別process groupも追跡。"""\nimport json\nfrom pathlib import Path\nimport subprocess\nimport time\n\nimport psutil\n\ndef save(path, data):\n    tmp = path.with_suffix(path.suffix + \'.tmp\')\n    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))\n    tmp.replace(path)\n\ndef run(command, logfile, *, timeout, deadline, cwd=None, env=None):\n    start = time.monotonic()\n    limit = min(start + timeout, deadline - 30)\n    if limit <= start:\n        raise TimeoutError(\'Notebookの時間予算がありません\')\n    owned = {}\n    def capture(pid):\n        try:\n            parent = psutil.Process(pid)\n            for p in [parent] + parent.children(recursive=True):\n                owned[p.pid] = p.create_time()\n        except psutil.NoSuchProcess:\n            pass\n    def alive():\n        found = []\n        for pid, birth in list(owned.items()):\n            try:\n                p = psutil.Process(pid)\n                if p.create_time() == birth and p.status() != psutil.STATUS_ZOMBIE:\n                    found.append(p)\n            except psutil.NoSuchProcess:\n                pass\n        return found\n    print(\'開始:\', logfile.name, flush=True)\n    proc = None\n    last = start\n    with logfile.open(\'w\') as log:\n        try:\n            proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,\n                                    cwd=cwd, env=env, start_new_session=True)\n            while proc.poll() is None:\n                capture(proc.pid)\n                if time.monotonic() >= limit:\n                    raise TimeoutError(f\'時間制限: {logfile.name}\')\n                if time.monotonic() - last >= 30:\n                    print(logfile.name, \'実行中 / 経過\', round((time.monotonic()-start)/60, 1), \'分\', flush=True)\n                    last = time.monotonic()\n                time.sleep(min(1, max(0.01, limit-time.monotonic())))\n            if proc.returncode != 0:\n                raise RuntimeError(f\'終了コード{proc.returncode}: {logfile}\')\n        finally:\n            if proc is not None:\n                capture(proc.pid)\n            for p in alive():\n                try:\n                    p.terminate()\n                except psutil.NoSuchProcess:\n                    pass\n            _, pending = psutil.wait_procs(alive(), timeout=5)\n            for p in pending:\n                try:\n                    p.kill()\n                except psutil.NoSuchProcess:\n                    pass\n            psutil.wait_procs(pending, timeout=5)\n            if proc is not None:\n                proc.wait(timeout=5)\n    print(\'完了:\', logfile.name, flush=True)\n    return time.monotonic() - start\n', 'find_distribution.py': '"""Kaggle入力の別名・リンクを辿り、固定Linux wheel一式を内容で選ぶ。"""\nimport hashlib\nimport json\nimport os\nfrom pathlib import Path\n\ndef select_distribution(root, expected, report_path):\n    root = Path(root)\n    report = dict(root=str(root), candidates=[], scan_errors=[], selected=None)\n    seen, directories = set(), set()\n    def error(exc):\n        report[\'scan_errors\'].append(str(exc))\n    # Path.rglobはPythonバージョンによりディレクトリのsymlinkを辿らない。\n    # 同一実体は一度だけ探索し、別名重複と循環リンクを避ける。\n    for directory, subdirs, names in os.walk(root, followlinks=True, onerror=error):\n        subdirs.sort()\n        try:\n            stat = os.stat(directory)\n        except OSError as exc:\n            error(exc)\n            subdirs[:] = []\n            continue\n        identity = (stat.st_dev, stat.st_ino)\n        if identity in seen:\n            subdirs[:] = []\n            continue\n        seen.add(identity)\n        if any(n.startswith(\'asrcaisim1-\') and n.endswith(\'.whl\') for n in names):\n            directories.add(Path(directory).resolve())\n    valid = []\n    for directory in sorted(directories, key=lambda p: (\'linux\' not in p.parts, str(p))):\n        item = dict(path=str(directory), missing=[], mismatched=[], read_errors=[])\n        if not (directory/\'requirements.txt\').is_file():\n            item[\'missing\'].append(\'requirements.txt\')\n        for name, digest in expected.items():\n            path = directory/name\n            if not path.is_file():\n                item[\'missing\'].append(name)\n                continue\n            try:\n                h = hashlib.sha256()\n                with path.open(\'rb\') as f:\n                    for chunk in iter(lambda: f.read(1024*1024), b\'\'):\n                        h.update(chunk)\n                if h.hexdigest() != digest:\n                    item[\'mismatched\'].append(name)\n            except OSError as exc:\n                item[\'read_errors\'].append(str(exc))\n        item[\'valid\'] = not (item[\'missing\'] or item[\'mismatched\'] or item[\'read_errors\'])\n        report[\'candidates\'].append(item)\n        if item[\'valid\']:\n            valid.append(directory)\n    if valid:\n        # 複数あっても全9ファイルが同じ固定hashなら同一の配布物。\n        report[\'selected\'] = str(valid[0])\n        report[\'identical_valid_copies\'] = len(valid)\n    Path(report_path).write_text(json.dumps(report, ensure_ascii=False, indent=2))\n    print(\'配布物候補:\', len(directories), \'固定Linux版と一致:\', len(valid), flush=True)\n    if not valid:\n        if not directories:\n            reason = \'入力からASRCAISim1のwheelを検出できません。Inputにasrc-simulator-distが追加されているか確認してください。\'\n        else:\n            reason = \'検出した配布物に、指定Linux wheel9個が揃いハッシュ一致する候補がありません。\'\n        raise RuntimeError(f\'{reason} 候補と不足/不一致の詳細: {report_path}\')\n    print(\'使用する配布物:\', valid[0], flush=True)\n    return valid[0]\n', 'validate_instrumented.py': '"""評価コードを変更せず、チーム単位の行動時間とプロセス最大RSSを記録。"""\nimport json\nimport os\nfrom pathlib import Path\nimport resource\nimport runpy\nimport sys\nimport time\n\ndef main():\n    metrics_path = Path(sys.argv[1])\n    sys.argv = [\'validate.py\'] + sys.argv[2:]\n    if hasattr(os, \'sched_getaffinity\'):\n        available = sorted(os.sched_getaffinity(0))\n        os.sched_setaffinity(0, available[:4])\n    import src.fight as fight\n    original = fight.wrap_get_action_from_obs\n    times = {\'Red\': [], \'Blue\': []}\n    def measured(args, time_out):\n        start = time.perf_counter()\n        try:\n            return original(args, time_out)\n        finally:\n            times[args[-1]].append(time.perf_counter()-start)\n    fight.wrap_get_action_from_obs = measured\n    try:\n        runpy.run_path(\'validate.py\', run_name=\'__main__\')\n    finally:\n        report = dict(peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,\n                      cpu_affinity=sorted(os.sched_getaffinity(0)),\n                      team_action_seconds=times,\n                      includes_first_model_load=True)\n        metrics_path.write_text(json.dumps(report, indent=2, allow_nan=False))\n\nif __name__ == \'__main__\':\n    main()\n', 'check_result.py': '"""エラー・タイムアウト・不正スコアを完走と誤認しない。"""\nimport json\nimport math\nfrom pathlib import Path\n\ndef check_result(dest, color):\n    dest = Path(dest)\n    result = json.loads((dest/\'0/validation_results.json\').read_text())\n    metrics = json.loads((dest/\'metrics.json\').read_text())\n    log = (dest/\'match.log\').read_text()\n    if any(s in log for s in (\'TimeOut\', \'Traceback (most recent call last)\', \'MemoryLimitExceed\')):\n        raise ValueError(\'対戦ログに例外またはタイムアウトがあります\')\n    if result[\'status\'] != \'success\' or result[\'own\'] != color or len(result[\'details\']) != 1:\n        raise ValueError(\'対戦未完了です\')\n    detail, = result[\'details\'].values()\n    if any(detail.get(k) for k in (\'error\', \'red_error_message\', \'blue_error_message\')):\n        raise ValueError(\'いずれかの陣営で行動エラーです\')\n    if not all(math.isfinite(detail[\'scores\'][c]) for c in (\'Red\', \'Blue\')):\n        raise ValueError(\'スコアが非有限です\')\n    if result[\'win\'] + result[\'loss\'] + result[\'draw\'] != 1:\n        raise ValueError(\'勝敗数が不正です\')\n    times = metrics[\'team_action_seconds\'][color]\n    if not times or not all(math.isfinite(t) and 0 <= t < 3.0 for t in times):\n        raise ValueError(\'行動時間3秒の検査に失敗しました\')\n    if not 0 < metrics[\'peak_rss_bytes\'] < 7.5*1024**3:\n        raise ValueError(\'最大RSS 7.5 GiBの検査に失敗しました\')\n    return dict(color=color, score=detail[\'scores\'][color],\n                outcome=next(k for k in (\'win\',\'loss\',\'draw\') if result[k]),\n                end_reason=detail[\'endReason\'], action_calls=len(times),\n                max_team_action_seconds=max(times),\n                peak_rss_bytes=metrics[\'peak_rss_bytes\'])\n'}
for name, content in HELPER_FILES.items():
    (HELPERS/name).write_text(content)
sys.path.insert(0, str(HELPERS))
from runtime import run, save
from artifacts import VENV, sha, read, find_inputs, make_zip, extract_zip, system_fingerprint, unpack_runtime, probe_offline
from find_distribution import select_distribution
from check_result import check_result
state = dict(status='preparing', zip_sha256=SPEC['zip_sha256'], source_run=SPEC['source_run'],
    matches=[], error_matches=0, active_match=None, planned_matches=0)
save(OUT/'summary.json', state)
try:
    candidates = []
    for path in find_inputs('/kaggle/input', 'summary.json'):
        data = read(path)
        if path.parent.name == SPEC['source_run'] and data.get('source_tree_sha256') == SPEC['source_tree_sha256']:
            candidates.append(path.parent)
    assert candidates, 'defence-ai3保存版2 OutputをInputへ追加してください'
    source = candidates[0]/'payload'
    for name, expected in SPEC['source_files'].items():
        assert sha(source/name) == expected, name
    PAYLOAD = OUT/'payload'
    for name, expected in SPEC['base_files'].items():
        dest = PAYLOAD/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source/name, dest)
    REPO = PAYLOAD/'eval'
    ZIP = OUT/SPEC['zip_name']
    make_zip(source/'eval/CpuCheckpoint', SPEC['agent_files'], ZIP)
    extract_zip(ZIP, REPO/'SubmissionAgent', SPEC['agent_files'], SPEC['zip_sha256'])
    state.update(status='zip_prepared', input_source=str(source))
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
print('固定ZIP確認:', ZIP, SPEC['zip_bytes'], 'bytes')
```

## セル2

```python
"""Notebook cell 2: 評価指定版を揃え、既知のmetadata矛盾は次セルで限定検査する。"""
import tempfile

assert state['status'] == 'zip_prepared'
try:
    assert Path('/usr/bin/python3.10').is_file()
    assert not VENV.exists(), '新しいCPUセッションで実行してください'
    # Notebookホストのinline表示用backendを、別venvへ持ち込まない。
    bootstrap = dict(os.environ, MPLBACKEND='Agg')
    bootstrap.pop('PIP_CONSTRAINT', None)
    bootstrap.pop('PIP_REQUIREMENT', None)
    run([sys.executable, '-m', 'pip', 'install', 'virtualenv'], OUT/'virtualenv_install.log',
        timeout=600, deadline=DEADLINE, env=bootstrap)
    run([sys.executable, '-m', 'virtualenv', '-p', '/usr/bin/python3.10', str(VENV)], OUT/'virtualenv.log',
        timeout=180, deadline=DEADLINE, env=bootstrap)
    PY = str(VENV/'bin/python')
    run([PY, '-m', 'pip', 'install', 'tensorflow==2.13.0', 'protobuf==4.25.8'], OUT/'tensorflow_install.log',
        timeout=30*60, deadline=DEADLINE, env=bootstrap)
    dist = select_distribution(Path('/kaggle/input'), SPEC['wheel_sha256'], OUT/'distribution_scan.json')
    overlay = Path(tempfile.mkdtemp(prefix='submission_dist_'))
    for name, expected in SPEC['wheel_sha256'].items():
        assert sha(dist/name) == expected
        (overlay/name).symlink_to(dist/name)
    (overlay/'requirements.txt').write_bytes((PAYLOAD/'requirements.txt').read_bytes())
    constraints = overlay/'constraints.txt'
    constraints.write_text('numpy==1.26.4\ntorch==2.7.0\npandas==2.1.4\nscikit-learn==1.6.1\n'
        'lightgbm==4.5.0\nopencv-python-headless==4.11.0.86\nray==2.46.0\n'
        'tensorflow==2.13.0\nprotobuf==4.25.8\ntyping-extensions==4.15.0\n')
    env = dict(bootstrap, DIST_DIR=str(overlay), VENV_DIR=str(VENV), REPO_DIR=str(REPO),
        PIP_CONSTRAINT=str(constraints), CUDA='0', CUDA_VISIBLE_DEVICES='', WITH_TF='0',
        OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
        PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=os.pathsep.join([str(REPO), str(HELPERS)]))
    run(['bash', str(PAYLOAD/'setup.sh'), 'validate'], OUT/'setup.log',
        timeout=45*60, deadline=DEADLINE, env=env, cwd=REPO)
    run([PY, '-m', 'pip', 'install', 'torch==2.7.0+cpu', '--index-url', 'https://download.pytorch.org/whl/cpu'],
        OUT/'cpu_torch.log', timeout=600, deadline=DEADLINE, env=env)
    # installedのtypingが依存解決時に据え置かれる場合も、検査対象を固定する。
    run([PY, '-m', 'pip', 'install', 'typing-extensions==4.15.0', 'protobuf==4.25.8'],
        OUT/'dependency_pins.log', timeout=300, deadline=DEADLINE, env=env)
    run([PY, '-m', 'pip', 'freeze'], OUT/'installed_packages.txt', timeout=120, deadline=DEADLINE, env=env)
    state['status'] = 'environment_prepared'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
```

## セル3

```python
assert state['status'] == 'environment_prepared'
try:
    run([PY, str(HELPERS/'check_runtime.py'), str(OUT/'environment.json')], OUT/'environment.log',
        timeout=300, deadline=DEADLINE, cwd=REPO, env=env)
    state['environment'] = read(OUT/'environment.json')
    state['status'] = 'runtime_checked'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
```

## セル4

```python
assert state['status'] == 'runtime_checked'
try:
    bundle = OUT/'submission_runtime_bundle'
    bundle.mkdir()
    for name, expected in SPEC['base_files'].items():
        dest = bundle/'payload'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PAYLOAD/name, dest)
    shutil.copytree(HELPERS, bundle/'helpers', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(ZIP, bundle/SPEC['zip_name'])
    run([PY, str(HELPERS/'pack_runtime.py'), str(bundle/'runtime.tar.gz')], OUT/'pack_runtime.log',
        timeout=45*60, deadline=DEADLINE, env=env)
    for name, expected in SPEC['bundle_files'].items():
        assert sha(bundle/name) == expected
    metadata = dict(status='ready_for_offline_check', source_run=SPEC['source_run'],
        zip_sha256=SPEC['zip_sha256'], runtime_sha256=sha(bundle/'runtime.tar.gz'),
        system=system_fingerprint(), files=SPEC['bundle_files'], environment=state['environment'])
    save(bundle/'bundle_manifest.json', metadata)
    state.update(status='bundle_ready', bundle=str(bundle.relative_to(OUT)),
        runtime_sha256=metadata['runtime_sha256'], runtime_bytes=(bundle/'runtime.tar.gz').stat().st_size,
        note='オンライン環境準備完了。Internet Offの別Notebookで8戦検査する。')
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    state['elapsed_seconds'] = time.monotonic()-STARTED
    save(OUT/'summary.json', state)
print(state['status'], OUT)
```
