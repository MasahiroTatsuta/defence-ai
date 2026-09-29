# H4混合と既存相手構成のGPU追加学習比較（2026-09-28）

新規Notebook（推奨名defence-ai7）へgpu_h4_comparison.ipynbをインポートする。
GPU T4・Internet On。GPU枠は画面で確認する。既存のdefence-ai6は検証済みInputとして残す。

Inputは次の2点。

- Dataset: masahirotatsuta/asrc-simulator-dist
- defence-ai6 保存版4のOutput（成功したH4疎通のソースと元Learner-50を含む）

古い準備Notebookは再実行しない。新しいSave & Run Allで4セルを実行する。
APIで2026-09-28にDataset保存版1とdefence-ai6保存版4を確認。入力のSHAを照合し、不足・不一致は開始前に停止。

## 固定する条件

| 条件 | A_control | B_h4 |
|---|---|---|
| 出発重み | 元のLearner-50 | 同じLearner-50 |
| 相手 | 既存のInitial/自己対戦/過去重みの選択 | カードの半分をH4、残りは同じ既存選択 |
| 学習時間目標 | 3時間 | 3時間 |
| 学習側陣営 | Blue/Red交互 | Blue/Red交互 |
| 保存重みの選択 | 正常時間終了時の最後の番号付き重み | 同じ基準 |

同じモデル・報酬・観測・行動表、2ワーカー/バッチ4/更新周期4/経験バッファ設定を維持。
optimizer/replayは条件ごとに新規作成する。疎通で得たLearner-2は出発点に使わない。
元の相手選択は直近コピー40%/Initial40%/過去重み20%（過去なしなら直近コピー）。
これは従来の相手構成を使う対照であり、従来のBlue固定等を含む実行全体の再現ではない。
両条件ともH4のモデル定義と登録処理を持つが、Aの対戦にH4を割り当てない。

疎通専用の先頭6カードは使わない。Bは番号0,1をH4、2,3を既存相手とし、4カード周期で繰り返す。
どちらもカード番号偶数でLearner Blue、奇数でLearner Red。完走末尾が周期途中なら件数差を記録する。
カード番号ごとに同じseedを使い、同じ番号の配置・機体性能が一致することを終了時に照合する。
Python/NumPy/torchの開始seedも固定する。ただし並列学習の処理順・GPU計算まで完全一致する保証はない。
同じ番号が違うWorkerに割り当たる場合もあり、全試合の軌跡を対応させた実験ではない。

## 時間と実行順

全体の目安6時間半〜7時間半、上限8時間。学習はA→Bの順に逐次実行し、それぞれ専用Rayクラスタを終了させる。
最初にBの新しいMatchMaker経由でLearner両陣営のCPU接続試験を各1戦行い、H4全行動を元Policyと照合する。
接続試験の重み更新はなく、両条件とも元のLearner-50を使う。提出CPU3秒検査ではない。

時間終了は元の学習処理が更新区切りで判定するため、**3時間ちょうどの計算量一致ではない**。
学習終了判定の超過は各15分以内、学習プロセスの外側上限は各3時間20分。終了待ちの試合も記録する。
実時間差が5分を超えた場合はtiming_review_requiredとして回収時に条件を再検討し、有利な方をそのまま採用しない。
設定時間、実時間、更新数、相手別生成数を残す。時間切れ・途中保存だけでは完了にしない。
Bを丸ごと実行する時間が残っていなければ開始せず、不完了としてAの結果も残す。

## 完了条件と次段階

初期重み厳密ロード・Learner-0との一致、実更新と有限loss/重み、全試合のLearner以外のデータ除外、
カードの陣営/相手割合/初期条件、3プロセスの登録、正常時間終了を検査する。
失敗時は停止してログと途中重みを保存し、自動再試行しない。actorログは各arm/ray_logs/へ。

出力gpu_h4_compare_<実行ID>/、成功状態passed_pending_recovery。
終了後は「回収してください」。推奨名以外ならNotebook名も添える。

**これは学習条件2つの準備・実行で、強さの判定は別のCPU独立評価。**
学習中の勝敗や都合のよい途中重みで選ばず、最後の重み2つと固定Learner-50をH4/BenchMark×赤青×未使用seedで比べる。
単一学習seedの比較であり、学習手法全般の優位まで主張しない。CPU評価Notebookは学習結果回収後に準備する。
提出候補の固定Learner-50とZIPは維持。新重みの3秒/7.5 GiB/オフラインと初回時間安定性は未確認。

## セル1

```python
import hashlib, json, os, shutil, subprocess, sys, tempfile, time, uuid
from pathlib import Path
from datetime import datetime, timezone
SMOKE_STARTED=time.monotonic()
SMOKE_DEADLINE=SMOKE_STARTED+8*3600
subprocess.run(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],check=True,timeout=30)
OUT=Path('/kaggle/working')/('gpu_h4_compare_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6])
OUT.mkdir();PAYLOAD=OUT/'payload';PAYLOAD.mkdir()
EXPECTED_MANIFEST={'source_sha256': {'sample/R8_contest_open_sample_M.yaml': 'f656de6ca8ba1a51e7d1cdd32b692350cab8245e0a09a4808dc76976bebc9fb5', 'sample/R8_contest_open_sample_S.yaml': '265e5d48c2ac3b562658176d520f645249371ca0a541caa8099e30f41197a4c7', 'sample/R8_contest_open_sample_S_kaggle.yaml': '256d8e38ac9f28bbf70ae6d9bf5d10bf43a3cc28471166ad489536b242f4ec4b', 'sample/R8_contest_open_sample_S_phase2.yaml': '82a61b3f66b5ae718c7ab889790df00d2c1ce6ca8ee7f55d629412ee87b2d498', 'sample/R8_contest_open_sample_S_smoketest.yaml': 'df772aba2232bf09fb9fc0028e2b263fd8fcbfba29d8fc46f09b6bb568b3ee19', 'sample/R8_contest_youth_sample_M.yaml': '16a94772d2fc3bce0d63a90bfb4a82a42772fb7cfc1315ec41e2aac8be187448', 'sample/R8_contest_youth_sample_S.yaml': '03a4ccbec6ecdc53e5d2188edaaa2af2c46d99ec164f54f4f0b09515649851f3', 'sample/configs/R8_contest_agent_ruler_reward_models.json': 'dfd1fc37c597a3708c8f1a93b893a2497220ba08929e136a22374b109213de2b', 'sample/configs/R8_contest_learning_config_M.json': '8c3cfcb66b7f4bb0ee69f76fd973d34609b63f329981fd7e04559cee0e0c918d', 'sample/configs/R8_contest_learning_config_S.json': '480192a1c88799e42f93c66a985322f70b6afda0d60960e13eed396ba7b173f3', 'sample/configs/R8_contest_learning_config_S_phase2_dense.json': '72fa120fa95fac16930e50629f32eb614f33cbbed8f4850c86785b90bd978583', 'sample/configs/R8_contest_open_asset_placeholder.json': 'd494fd55f43197fb6a4de9c6093f3cfc7b9fc3b557edc78dca46dbcefeb74212', 'sample/configs/R8_contest_open_mission_config.json': 'e0ea4fe466ecf046b0fb5f277448492b91695bbea4afcf45d47c8dc96cc8087a', 'sample/configs/R8_contest_youth_asset_placeholder.json': '48193fa658ee4a0d2d3047eba4bad00dd86749cef4427ad850d3e99a35b16692', 'sample/configs/R8_contest_youth_mission_config.json': '8bb64bf0cc1a4faa2194ba80d9c33942a9fe54cdd7c288808f4c916e684459f0', 'sample/handyrl/ReplayBuffer.py': 'd1e8455d02c865e341e7552be669a64756e8424125bbb943e90ff742b158605f', 'sample/handyrl/agent.py': '14206aab65e908fb92b1713615df05ec387e40fae87f273206fd235f85c51c37', 'sample/handyrl/batcher.py': '3b2c2c28b0cc7588e13b31726627fcaba8103b6194f7b96c3a3f1ccae046c030', 'sample/handyrl/environment.py': 'c266cd0ac3bbf930121528df4eacd2067f36f5d6f168d665a21e11d0f0f46804', 'sample/handyrl/envs/ASRC/ASRCAISim1.py': '38ae94e632e862fdcad0223e97ab0d9347aa272029663619aee87054703d54ef', 'sample/handyrl/evaluation.py': 'ddf6203f9e5eb5ee62deca57db89eb86ed7fa48ba1a84fcf657b3da302281479', 'sample/handyrl/generation.py': '34e08618080e6d3a37390931670840f3ff80c5f887cf0dc6a37468704ab8fc17', 'sample/handyrl/losses.py': '32ecccc040abfe3186a9ad8d780772bdcf1eb4adcf0e7e6c37c62e2ac4769ef9', 'sample/handyrl/model.py': 'b028769a5c6c5d1f18315c0448c907c54145fdf506ab99bd8305ad75d94a17f2', 'sample/handyrl/train.py': '56d24932467c517341db41904c9eb78c2ed9cf0822dcdcdc0304bd393e95fe3c', 'sample/handyrl/util.py': '235bbb583b61c71150153ecb67f5727e0c5475ee863d130db641796f3037c2f5', 'sample/handyrl/worker.py': '875cd3232c1e98a7f9e08262e117a7bd8bf993dbda93105c1643a34f86c281f2', 'sample/main.py': '9638dfca81158d0e259a772a45ef4c4a27388d8274408a07e6652524d5fa443d', 'module/r8_contest_sample/GenericTorchModelUtil.py': 'e4af2c3704954828834242b24f86748acc0508e0921506c0a5163b2e20f491c7', 'module/r8_contest_sample/PyVirtualSimulatorSample.py': 'e6f3c6ddb490168ab81493745fcb0ad3e527f40db84c188cb026fed2ae40310c', 'module/r8_contest_sample/R8ContestPyAgentSample01.py': 'e064fcd0fb70100b2b2ed7671fa53547baa0c3b697a61457a1c30d2385c0d745', 'module/r8_contest_sample/R8ContestPyRewardSample01.py': '9535aa02be94238a8297e2b0a82dc22fc44dffb6c4d0ec3b5ffe919b70ef89a1', 'module/r8_contest_sample/R8ContestPyRewardSample02.py': 'c96c957a663e2d903142cd136814793c89d12d341254fe221b96b7c6af86501d', 'module/r8_contest_sample/R8ContestTorchNNSampleForHandyRL.py': '64df56b1babbd3bd0126af1382a8981ff76287ab4c8c6cee50970362ac1d6be1', 'module/r8_contest_sample/R8ContestTorchNNSampleForRay.py': '8a2d817c01ad8ec5556684f0c677301bdf94f3b4ae492a8e30223f737fcd29aa', 'module/r8_contest_sample/SetTransformer.py': '522d8d2933a8d7caf51f8e1f54e7c6e7930c0d8635ff22aa0feb128ea82ca30a', 'module/r8_contest_sample/__init__.py': '54a46864f0f70cb045e5a662bc16b092940a7840e44e125cfce5c3b4f13f55d8', 'helpers/runtime.py': '0c0ab718afc4ed204fe3fc42ab4b0fff5d30cddaa7160e5b51d4efb7f9fb7db1', 'helpers/find_distribution.py': 'd5a666872758acde4b261ae617e70fa57c5ea04e78e9d4e0079d9420fbe17b57', 'helpers/launch_training.py': '3bfdefffc42fccb0e7f34569cd7145b5d9549b42c593db2b47553dce04b979f4', 'helpers/smoke_config.py': '81ec22d2f6a9cadc97659fac4ba69a94d2c41f515fd4ccad1d982223fe7d659f', 'helpers/prepare_training.py': '7ae869ddba89af783aadfdbcbfc9e7b290674acf3630f3d07069c1ff89d900a3', 'helpers/environment_check.py': 'b6d8c33f969850663f906abbda98042be725dd2a81b3a6fbcd81c196e224a1ae', 'helpers/verify_checkpoint.py': 'f93acf10b8f7086a116b3e2a71c77e0bd9b1e46ad0860edfdd2a472411e640e9', 'setup.sh': 'cb1a99d6966e9c530875e85c4a04ce27e742da97aca5a2bef64342cfc260757a', 'requirements.txt': '0c8674efc40fd7439a11eee302a24bbf0fbdcf94444681d47735ae2113e623f4', 'module/H4/__init__.py': '042a57daab944b3859a05ee86f79b38d51e4dd7bb1a20a8e51e529953c9b30b7', 'module/H4/baseline_policy.py': '9adcb498fe24f3914be65472f6b623d721f48fed3ffa1a3bdf6a05fe695ab2e7', 'module/H4/agent.py': '58b3a56f7911b424f5842cca0b9c5eccf46040676076ab1758f23bc76b20d7c5', 'module/H4/args.json': '22ca17d2d2f9f44e52f96ca9f40a32d1d60b647eadb504a1a2a54eddea7ced07', 'module/H4/config.json': '7ae285da505f6dc5ffb1b06b0d06043d76a45a74d472fa575b46743c3136edc3', 'helpers/verify_smoke.py': 'ad9dc92c6bc2e8cd0463c08aa0d31d41f53c3593c2c0a8c1040a59ee56f17b59', 'helpers/h4_bridge.py': '2bedfbe414a6939ff89a2d24fb8d83fd1b573c37613ca12957eb5073672ba8dc', 'helpers/mixed_matchmaker.py': '2ed5e60c3fa4c86393f6f61bdce361c5664693d7b22dc7c8a999630290e5ccdb', 'helpers/strict_start.py': '9169cc6e1759bf8c97cce8be0f4b363ae67c031a599b690c600e51719c30676d', 'helpers/episode_audit.py': '0bfbc39ea5b2441eee5715d3d8500e33c92fc433dad32dfe67be687c3a3b46c0', 'helpers/preflight.py': 'b34484d5a366ddf3d6492bab7187f1fd4c1a9b2913405fdd5e31af696899e5a0'}, 'wheel_sha256': {'asrcaisim1-2.0.1-py3-none-any.whl': '10a9b4ded182c40294a2d7a98f124d8bca623c882eae3adf3231f5af77edacfb', 'basicagentutility-1.0.1-py3-none-any.whl': 'c3d07ce8e731138da43f77a6f912e5353879ed6a0349e795416a47591ed0a61c', 'basicairtoaircombatmodels01-1.0.1-py3-none-any.whl': '903a387fb928fc0b92291e48f0a450617542d78b737561c4affd9090eabc1c5b', 'handyrlutility-1.0.0-py3-none-any.whl': '6ac3dd64ff475df336ac0f72ef7d41c152b449d1213dafc2f9a1a4705070c9b8', 'matchmaker-1.0.0-py3-none-any.whl': '5ad549d69b6567c08f3ef7fcd92f24b5b81a5884b2886426fb4b8407a5aa88d7', 'r8_contest_models-1.0.0-py3-none-any.whl': '5e527b90eb4ab49db72ce1460584280a9a64d0b74dc071c6974df56ca2bac5cd', 'rayutility-1.0.0-py3-none-any.whl': '5d59210f200ec931c1f6190de8305b14b3d93dcbbed6ff8beb1c405e4912f0a3', 'supervised-1.0.0-py3-none-any.whl': 'd17e7247a90e69e514f6d74512fe351f5e5fd2de5735edc547c2a6103199e35e', 'torch_truncnorm-1.0.0-py3-none-any.whl': '42337defff19e18a7bc383f0e393cc23d4d28702b461088a3d533f303ae6915f'}}
MANIFEST_SHA256='d6da301b4ac2340518de56408a1061a5baa2a840da1f388d937a9b4fe9f48891'
HELPERS={'comparison_matchmaker.py': '"""既存相手構成とH4半分の比較。各カードの配置乱数・陣営を事前固定する。"""\nimport copy\nimport numpy as np\nfrom r8_contest_models.R8ContestTwoTeamCombatMatchMaker import R8ContestTwoTeamCombatMatchMaker\n\n\nclass ComparisonMatchMaker(R8ContestTwoTeamCombatMatchMaker):\n    def makeNextMatch(self,matchType,worker_index):\n        i=getattr(self,\'comparison_index\',0)\n        seed=int(self.config[\'comparison_seed\'])+i\n        state=np.random.get_state();rng=self.random\n        try:\n            np.random.seed(seed);self.random=np.random.RandomState(seed)\n            card=super().makeNextMatch(matchType,worker_index)\n        finally:\n            np.random.set_state(state);self.random=rng\n        card[\'comparison\']=dict(index=i,seed=seed,mode=self.config[\'comparison_mode\'])\n        self.comparison_index=i+1\n        return card\n\n    def setAgent(self,ret,matchType,worker_index):\n        # H4へ置換するカードでも元の選択を実行し、配置生成への乱数消費を揃える。\n        ret=super().setAgent(ret,matchType,worker_index)\n        i=getattr(self,\'comparison_index\',0)\n        mode=self.config[\'comparison_mode\'];assert mode in (\'control\',\'h4_half\')\n        own,enemy=self.teams\n        if mode==\'h4_half\' and i%4<2:\n            ret[enemy]=dict(Policy=\'H4\',Weight=-1,Suffix=\'\',MultiPort=False)\n        if i%2:ret[own],ret[enemy]=ret[enemy],ret[own]\n        for team,info in ret.items():\n            if info[\'Weight\']>=0:info[\'Suffix\']=\'_Past_\'+team\n        assert sum(info[\'Policy\']==\'Learner\' and info[\'Weight\']==-1 for info in ret.values())==1\n        return copy.deepcopy(ret)\n', 'prepare_pair.py': '"""同一Learner-50・同一更新設定で2つの独立した学習設定を生成。"""\nimport copy\nimport hashlib\nimport json\nfrom pathlib import Path\nimport shutil\nimport sys\nimport yaml\nfrom prepare_training import prepare,WEIGHT_SHA\n\nARMS={\'A_control\':\'control\',\'B_h4\':\'h4_half\'}\nSECONDS=10800\nSEED=26092810\n\n\ndef normalized(config):\n    result=copy.deepcopy(config)\n    result[\'save_dir\']=\'<arm>/training\'\n    result[\'policy_config\'][\'Learner\'][\'initial_weight\']=\'<arm>/Learner-50.pth\'\n    result[\'match_maker_args\'][\'comparison_mode\']=\'<mode>\'\n    return result\n\n\ndef main(out,sample):\n    assert hashlib.sha256((out/\'Learner-50.pth\').read_bytes()).hexdigest()==WEIGHT_SHA\n    configs={}\n    for arm,mode in ARMS.items():\n        dest=out/arm;dest.mkdir()\n        shutil.copy2(out/\'Learner-50.pth\',dest/\'Learner-50.pth\')\n        config=prepare(dest,sample)\n        config[\'train_args\'][\'Learner\'].update(epochs=-1,time_limit=SECONDS,seed=SEED)\n        config[\'match_maker_args\'].update(match_maker_class=\'ComparisonMatchMaker\',comparison_mode=mode,\n                                        comparison_seed=SEED,seed=SEED)\n        config[\'env_args\'][\'env_config\'][\'config\'].append(dict(Manager=dict(seed=SEED)))\n        (dest/\'training_config.yaml\').write_text(yaml.safe_dump(config,sort_keys=False))\n        (dest/\'experiment.json\').write_text(json.dumps(dict(experiment=\'h4_gpu_comparison\',arm=arm,mode=mode,\n            initial_weight_sha256=WEIGHT_SHA,seed=SEED,target_seconds=SECONDS,checkpoint_before_changes=\'0919164\',\n            selection=\'last_numbered_checkpoint_after_normal_time_limit\',full_resume=False),indent=2))\n        configs[arm]=config\n    assert normalized(configs[\'A_control\'])==normalized(configs[\'B_h4\'])\n    print(\'Prepared A_control and B_h4; only paths/opponent mode differ.\',flush=True)\n\n\nif __name__==\'__main__\':main(Path(sys.argv[1]).resolve(),Path.cwd())\n', 'launch_compare.py': '"""Kaggle専用。CPU数とGPU数を固定した専用Rayクラスタで比較の片条件を学習。"""\nimport json\nimport os\nfrom pathlib import Path\nimport sys\nimport tempfile\nimport shutil\n\nimport ray\nimport torch\nimport yaml\nfrom main import custom_classes\nfrom h4_bridge import FrozenH4Model, register\nfrom comparison_matchmaker import ComparisonMatchMaker\nfrom strict_start import StrictStartModel\ncustom_classes = dict(custom_classes, FrozenH4Model=FrozenH4Model, ComparisonMatchMaker=ComparisonMatchMaker,\n                      R8ContestTorchNNSampleForHandyRL=StrictStartModel)\nfrom handyrl.train import train_main\n\ndef preserve_ray_logs(ray_tmp,out):\n    """この実行が所有するRayのactor stderr/stdoutを、失敗時もOutputへ残す。"""\n    dest=out/\'ray_logs\';dest.mkdir(parents=True,exist_ok=True)\n    logs=Path(ray_tmp)/\'session_latest/logs\'\n    for pattern in (\'worker-*.out\',\'worker-*.err\',\'raylet.out\',\'raylet.err\'):\n        for source in logs.glob(pattern):\n            shutil.copy2(source,dest/source.name)\n\ndef initialize():\n    import random\n    import numpy as np\n    from prepare_pair import SEED\n    random.seed(SEED);np.random.seed(SEED);torch.manual_seed(SEED)\n    register()\n\n\ndef main():\n    config_path = Path(sys.argv[1]).resolve()\n    out = config_path.parent\n    args = yaml.safe_load(config_path.read_text())\n    if not torch.cuda.is_available():\n        raise RuntimeError(\'GPUが利用できません。GPUセッションとCUDA版torchを確認してください\')\n    extra_path = os.environ[\'PYTHONPATH\']\n    # 指定先への接続は行わず、このプロセスが所有するクラスタを新規作成する。\n    ray_tmp = tempfile.mkdtemp(prefix=\'h4_gpu_ray_\', dir=\'/tmp\')\n    ray.init(address=\'local\', namespace=\'gpu_smoke\', num_cpus=4, num_gpus=1,\n             include_dashboard=False, _temp_dir=ray_tmp,\n             object_store_memory=512*1024*1024,\n             runtime_env={\'env_vars\': {\'PYTHONPATH\': extra_path,\n                                      \'OMP_NUM_THREADS\':\'1\', \'MKL_NUM_THREADS\':\'1\',\n                                      \'OPENBLAS_NUM_THREADS\':\'1\',\n                                      \'H4_AUDIT_DIR\':str(out/\'episode_audit\')}})\n    try:\n        (out/\'ray_resources.json\').write_text(json.dumps(ray.cluster_resources(), indent=2))\n        assert ray.cluster_resources().get(\'GPU\', 0) == 1\n        args[\'ray_args\'] = dict(namespace=\'gpu_smoke\', head_ip_address=\'auto\',\n                                entrypoint_ip_address=\'127.0.0.1\',\n                                node_ip_address=ray._private.services.get_node_ip_address())\n        args[\'custom_classes\'] = custom_classes\n        args[\'teams\'] = args[\'match_maker_args\'].get(\'teams\', [\'Blue\',\'Red\'])\n        args[\'env_args\'][\'env_config\'][\'cwd\'] = os.getcwd()\n        def importer():\n            import sys\n            for path in extra_path.split(os.pathsep):\n                if path and path not in sys.path:\n                    sys.path.insert(0, path)\n            import r8_contest_sample\n            from launch_compare import initialize\n            initialize()\n        args[\'env_args\'][\'env_config\'][\'additionalInitializer\'] = importer\n        train_main(args)\n    finally:\n        try:\n            ray.shutdown()\n        finally:\n            try:\n                preserve_ray_logs(ray_tmp,out)\n            except Exception as exc:\n                print(\'Rayログ保存エラー:\',repr(exc),flush=True)\n\nif __name__ == \'__main__\':\n    main()\n', 'preflight_compare.py': '"""Kaggle専用。実HandyRL環境で両陣営の全H4行動を元Policyと照合。Rayは起動しない。"""\nimport copy\nimport hashlib\nimport json\nimport os\nfrom pathlib import Path\nimport random\nimport sys\nimport time\nimport numpy as np\nimport torch\nimport yaml\nimport H4\nfrom h4_bridge import FrozenH4Model,register,policy_args\nfrom strict_start import StrictStartModel\nfrom comparison_matchmaker import ComparisonMatchMaker\nfrom handyrl.model import ModelWrapper\nfrom handyrl.envs.ASRC.ASRCAISim1 import Environment\nfrom ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass\nfrom main import custom_classes\nfrom prepare_training import WEIGHT_SHA\nfrom episode_audit import native\n\n\ndef main(config_path,color):\n    out=config_path.parent;dest=out/(\'preflight_\'+color+\'.json\');report=dict(status=\'running\',learner_color=color)\n    started=time.monotonic()\n    try:\n        assert not torch.cuda.is_available(),\'preflight is CPU only\'\n        os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4]);torch.set_num_threads(1)\n        seed=26092801 if color==\'Blue\' else 26092802\n        random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)\n        config=yaml.safe_load(config_path.read_text())\n        args=copy.deepcopy(config[\'env_args\']);args.update(teams=[\'Blue\',\'Red\'],policy_config=copy.deepcopy(config[\'policy_config\']),id=0)\n        args[\'env_config\'][\'cwd\']=str(Path.cwd());args[\'env_config\'][\'additionalInitializer\']=register\n        args[\'env_config\'][\'config\'].append(dict(Manager=dict(seed=seed)))\n        report[\'stage\']=\'environment_construct\'\n        env=Environment(args)\n        simulator_seed=env.env.getManagerConfig()()[\'seed\']\n        assert simulator_seed==seed+1, \'unexpected worker seed offset\'\n        report.update(stage=\'match_reset\',seed=seed,simulator_seed=simulator_seed)\n        maker=ComparisonMatchMaker(dict(config[\'match_maker_args\'],policy_config=config[\'policy_config\']))\n        maker.comparison_index=0 if color==\'Blue\' else 1\n        match=maker.makeNextMatch(\'preflight\',0);env.setMatch(match);env.reset()\n        assert match[\'teams\'][color][\'Policy\']==\'Learner\' and match[\'teams\'][color][\'Weight\']==-1\n        initial=Path(config[\'policy_config\'][\'Learner\'][\'initial_weight\']);assert hashlib.sha256(initial.read_bytes()).hexdigest()==WEIGHT_SHA\n        report[\'stage\']=\'model_load\'\n        models={}\n        for name,cls in ((\'Learner\',StrictStartModel),(\'H4\',FrozenH4Model)):\n            pc=env.policy_config[name];model_config=copy.deepcopy(pc.get(\'model_config\',{}))\n            model_config.update(custom_classes=custom_classes,auxiliary_task_truth_space=pc[\'auxiliary_task_truth_space\'])\n            model=cls(pc[\'observation_space\'],pc[\'action_space\'],getActionDistributionClass(pc[\'action_space\']),model_config)\n            if name==\'Learner\':model.load_state_dict(torch.load(initial,map_location=\'cpu\',weights_only=True),strict=True)\n            model.eval();models[name]=ModelWrapper(model)\n        reference=H4.getUserPolicy(policy_args());hidden={};counts={\'Learner\':0,\'H4\':0};steps=0\n        report[\'stage\']=\'match_loop\'\n        while not env.terminal():\n            actions={p:None for p in env.players()}\n            for p in env.turns():\n                name=env.policy_map[p];assert name in models\n                if p not in hidden:hidden[p]=models[name].init_hidden()\n                obs=env.observation(p);outputs=models[name].inference(obs,hidden[p]);hidden[p]=outputs.get(\'hidden\')\n                action=models[name].get_action_dist(outputs[\'policy\'],env.legal_actions(p)).sample(False,None)\n                if name==\'H4\':\n                    full_name,_=env.player_list[p]\n                    expected=reference.step(obs,0.,False,None,full_name,env.observation_space(p),env.action_space(p))\n                    assert action==expected,\'H4 adapter diverged from frozen Policy\'\n                assert env.action_space(p).contains(action)\n                actions[p]=action;counts[name]+=1\n            env.step(actions);steps+=1\n            if steps>3000:raise RuntimeError(\'preflight step budget exceeded\')\n        assert min(counts.values())>0 and steps>0\n        report.update(status=\'passed\',stage=\'complete\',seed=seed,steps=steps,policy_calls=counts,all_h4_actions_equal=True,\n                      initial_weight_sha256=WEIGHT_SHA,match_info=match,outcome=env.outcome(),score=env.score(),\n                      note=\'学習環境への接続確認。提出の3秒検査・性能評価ではない。\')\n    except Exception as exc:\n        report.update(status=\'failed\',reason=str(exc));raise\n    finally:\n        report[\'elapsed_seconds\']=time.monotonic()-started\n        dest.write_text(json.dumps(native(report),ensure_ascii=False,indent=2,allow_nan=False))\n        print(report[\'status\'],color,report[\'elapsed_seconds\'],flush=True)\n\n\nif __name__==\'__main__\':main(Path(sys.argv[1]).resolve(),sys.argv[2])\n', 'verify_arm.py': '"""Kaggle専用。3時間の正常終了、固定初期値、全対戦カードと学習除外を検査。"""\nfrom collections import Counter\nimport csv\nimport hashlib\nimport json\nfrom pathlib import Path\nimport re\nimport sys\nfrom prepare_pair import ARMS,SECONDS,SEED\n\n\ndef check_records(out,report):\n    mode=ARMS[out.name]\n    log=(out/\'training.log\').read_text()\n    elapsed=[float(x) for x in re.findall(r\'elapsedTime ([0-9.]+) sec\\.\',log)]\n    assert elapsed and \'Time limit reached.\' in log and \'Learner finished server\' in log\n    duration=max(elapsed)\n    assert SECONDS<=duration<=SECONDS+900,(\'training duration outside budget\',duration)\n    assert report[\'epoch\']>=3 and report[\'optimizer_updates\']>0 and report[\'generated_matches\']>14\n    fatal=r\'Traceback \\(most recent call last\\)|ActorDiedError|RayTaskError|CUDA out of memory|RuntimeError:|std::exception\'\n    for p in [out/\'training.log\',*(out/\'ray_logs\').glob(\'worker-*\')]:assert not re.search(fatal,p.read_text()),p.name\n    audits=[json.loads(p.read_text()) for p in (out/\'episode_audit\').glob(\'*.json\')]\n    rows=[]\n    for p in out.glob(\'training/*/matches/matches*.csv\'):\n        with p.open() as f:rows.extend(csv.DictReader(f))\n    assert len(rows)==len(audits)==report[\'generated_matches\']\n    assert sorted(int(r[\'Episode\']) for r in rows)==list(range(1,len(rows)+1))\n    assert sorted(a[\'match_info\'][\'comparison\'][\'index\'] for a in audits)==list(range(len(audits)))\n    counts=Counter();sides=Counter();audit_keys=Counter()\n    for a in audits:\n        assert a[\'h4_excluded_from_learning\'] and a[\'trainable_players\']==4 and a[\'steps\']>0\n        assert a[\'policy_map\'].count(\'Learner\')==4\n        card=a[\'match_info\'];tag=card[\'comparison\'];i=tag[\'index\']\n        assert tag[\'mode\']==mode and tag[\'seed\']==SEED+i\n        own=\'Blue\' if i%2==0 else \'Red\';enemy=\'Red\' if own==\'Blue\' else \'Blue\'\n        teams=card[\'teams\'];assert teams[own][\'Policy\']==\'Learner\' and teams[own][\'Weight\']==-1 and teams[own][\'Suffix\']==\'\'\n        op=teams[enemy];assert op[\'Policy\'] in (\'H4\',\'Initial\',\'Learner\')\n        expected_h4=mode==\'h4_half\' and i%4<2\n        assert (op[\'Policy\']==\'H4\')==expected_h4\n        if op[\'Policy\']==\'Learner\':assert op[\'Weight\']>=0 and op[\'Suffix\']==\'_Past_\'+enemy\n        else:assert op[\'Weight\']==-1 and op[\'Suffix\']==\'\'\n        counts[op[\'Policy\']]+=1;sides[own]+=1\n        audit_keys[(teams[\'Blue\'][\'Policy\'],teams[\'Red\'][\'Policy\'],a[\'steps\'])]+=1\n    def label(text):\n        return next(name for name in (\'Learner\',\'Initial\',\'H4\') if text.startswith(name))\n    assert audit_keys==Counter((label(r[\'Blue\']),label(r[\'Red\']),int(r[\'numSteps\'])) for r in rows)\n    assert counts[\'Initial\']>0 and counts[\'Learner\']>0 and abs(sides[\'Blue\']-sides[\'Red\'])<=1\n    if mode==\'h4_half\':assert counts[\'H4\']>=2\n    else:assert counts[\'H4\']==0\n    registrations=[json.loads(p.read_text()) for p in (out/\'process_initialization\').glob(\'*.json\')]\n    assert len(registrations)==3 and all(r[\'h4_registered\'] and r[\'episode_audit_installed\'] for r in registrations)\n    return dict(mode=mode,target_training_seconds=SECONDS,training_elapsed_seconds=duration,\n                time_limit_overshoot_seconds=duration-SECONDS,target_epochs=None,reached_target=True,\n                audited_episodes=len(audits),training_opponents=dict(counts),learner_sides=dict(sides),registered_processes=3)\n\n\ndef main(out):\n    import torch\n    from verify_checkpoint import verify\n    from prepare_training import WEIGHT_SHA\n    dest=out/\'checkpoint_check.json\'\n    try:\n        report=verify(out);report.update(check_records(out,report))\n        assert hashlib.sha256((out/\'Learner-50.pth\').read_bytes()).hexdigest()==WEIGHT_SHA\n        initial=torch.load(out/\'Learner-50.pth\',map_location=\'cpu\',weights_only=True)\n        zero,=out.glob(\'training/*/policies/weight_pool/Learner-0.pth\')\n        actual=torch.load(zero,map_location=\'cpu\',weights_only=True)\n        final=torch.load(out/report[\'checkpoint\'],map_location=\'cpu\',weights_only=True)\n        assert set(actual)==set(initial)==set(final)\n        assert all(torch.equal(actual[k],initial[k]) for k in initial)\n        assert any(not torch.equal(final[k],initial[k]) for k in initial)\n        report.update(initial_weight_verified=True,initial_weight_sha256=WEIGHT_SHA,changed_from_initial=True,\n                      selection=\'last_numbered_checkpoint_after_normal_time_limit\',\n                      note=\'時間目標を揃えた追加学習。CPU独立評価・提出検査は未実行。\')\n    except Exception as exc:\n        dest.write_text(json.dumps(dict(status=\'failed\',reason=str(exc)),ensure_ascii=False));raise\n    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))\n    print(json.dumps(report,ensure_ascii=False,indent=2))\n\n\nif __name__==\'__main__\':main(Path(sys.argv[1]).resolve())\n', 'verify_pair.py': '"""両条件の設定差、共通番号の配置・性能、初期値と完了状態を照合。torch不要。"""\nimport json\nfrom pathlib import Path\nimport sys\nimport yaml\nfrom prepare_pair import ARMS,normalized\n\n\ndef main(out):\n    dest=out/\'comparison_check.json\'\n    try:\n        configs={arm:yaml.safe_load((out/arm/\'training_config.yaml\').read_text()) for arm in ARMS}\n        assert normalized(configs[\'A_control\'])==normalized(configs[\'B_h4\'])\n        reports={arm:json.loads((out/arm/\'checkpoint_check.json\').read_text()) for arm in ARMS}\n        assert all(r[\'status\']==\'passed\' and r[\'reached_target\'] and r[\'initial_weight_verified\'] for r in reports.values())\n        assert reports[\'A_control\'][\'initial_weight_sha256\']==reports[\'B_h4\'][\'initial_weight_sha256\']\n        for color in (\'Blue\',\'Red\'):\n            pre=json.loads((out/\'B_h4\'/f\'preflight_{color}.json\').read_text())\n            assert pre[\'status\']==\'passed\' and pre[\'all_h4_actions_equal\']\n        cards={arm:{a[\'match_info\'][\'comparison\'][\'index\']:a[\'match_info\'] for a in\n                    (json.loads(p.read_text()) for p in (out/arm/\'episode_audit\').glob(\'*.json\'))} for arm in ARMS}\n        common=sorted(cards[\'A_control\'].keys()&cards[\'B_h4\'].keys());assert len(common)>14\n        for i in common:\n            a=cards[\'A_control\'][i];b=cards[\'B_h4\'][i]\n            assert a[\'common\']==b[\'common\'],(\'asset spec mismatch\',i)\n            for team in (\'Blue\',\'Red\'):assert a[\'teams\'][team][\'InitialState\']==b[\'teams\'][team][\'InitialState\'],(\'placement mismatch\',i,team)\n        gap=abs(reports[\'A_control\'][\'training_elapsed_seconds\']-reports[\'B_h4\'][\'training_elapsed_seconds\'])\n        report=dict(status=\'passed_pending_recovery\',arms=reports,matched_initial_cards=len(common),\n                    training_duration_gap_seconds=gap,timing_review_required=gap>300,\n                    note=\'同じ3時間目標、実停止時間差も記録。300秒超の差は回収時に比較条件を再検討。強さはCPU独立評価前。\')\n    except Exception as exc:\n        dest.write_text(json.dumps(dict(status=\'failed\',reason=str(exc)),ensure_ascii=False));raise\n    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))\n    print(json.dumps(report,ensure_ascii=False,indent=2))\n\n\nif __name__==\'__main__\':main(Path(sys.argv[1]).resolve())\n'}
SOURCE_RUN='gpu_h4_smoke_20260928T081439Z_529746'

seen=set();candidates=[]
for directory,subdirs,names in os.walk('/kaggle/input',followlinks=True):
    stat=os.stat(directory);identity=(stat.st_dev,stat.st_ino)
    if identity in seen:subdirs[:]=[];continue
    seen.add(identity)
    if Path(directory).resolve().name==SOURCE_RUN and 'summary.json' in names:candidates.append(Path(directory))
source=None
for candidate in sorted(candidates):
    data=json.loads((candidate/'summary.json').read_text())
    manifest={k:data[k] for k in ('source_sha256','wheel_sha256')}
    if data['status']=='passed_pending_recovery' and data['checkpoint_check']['status']=='passed' and manifest==EXPECTED_MANIFEST:
        source=candidate;break
if source is None:raise FileNotFoundError('Inputにdefence-ai6保存版4 Outputが必要です')
SOURCE_HASHES=dict(EXPECTED_MANIFEST['source_sha256']);WHEEL_HASHES=EXPECTED_MANIFEST['wheel_sha256']
for name,digest in SOURCE_HASHES.items():
    src=source/'payload'/name;dest=PAYLOAD/name
    assert src.resolve().is_relative_to((source/'payload').resolve()) and dest.resolve().is_relative_to(PAYLOAD.resolve())
    content=src.read_bytes();assert hashlib.sha256(content).hexdigest()==digest,name
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(content)
BASE_SOURCE_HASHES=dict(SOURCE_HASHES)
weight_sha='0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d'
assert hashlib.sha256((source/'Learner-50.pth').read_bytes()).hexdigest()==weight_sha
shutil.copy2(source/'Learner-50.pth',OUT/'Learner-50.pth')
for name,content in HELPERS.items():
    (PAYLOAD/'helpers'/name).write_text(content)
    SOURCE_HASHES['helpers/'+name]=hashlib.sha256(content.encode()).hexdigest()
sys.path.insert(0,str(PAYLOAD/'helpers'))
from runtime import run,save
from find_distribution import select_distribution
REPO=PAYLOAD/'sample'
state=dict(status='preparing',comparison_revision=1,source_run=SOURCE_RUN,base_manifest_sha256=MANIFEST_SHA256,
           base_source_sha256=BASE_SOURCE_HASHES,source_sha256=SOURCE_HASHES,wheel_sha256=WHEEL_HASHES,
           initial_weight_sha256=weight_sha,training_target_seconds_per_arm=10800,notebook_budget_seconds=28800,arms={})
save(OUT/'summary.json',state)
print('GPU比較の保存先:',OUT)
```

## セル2

```python
try:
    # 旧Datasetのwheelは同一。依存指定だけ更新版へ置換した一時ディレクトリを使用。
    dist = select_distribution(Path('/kaggle/input'), WHEEL_HASHES, OUT/'distribution_scan.json')
    save(OUT/'dataset_requirements.json',{'original':(dist/'requirements.txt').read_text(),
                                        'effective':(PAYLOAD/'requirements.txt').read_text()})
    overlay = Path(tempfile.mkdtemp(prefix='gpu_smoke_dist_'))
    for name,digest in WHEEL_HASHES.items():
        wheel = dist/name
        assert hashlib.sha256(wheel.read_bytes()).hexdigest()==digest, f'配布wheel不一致: {name}'
        (overlay/name).symlink_to(wheel)
    (overlay/'requirements.txt').write_bytes((PAYLOAD/'requirements.txt').read_bytes())
    constraints = overlay/'constraints.txt'
    constraints.write_text('numpy==1.26.4\ntorch==2.7.0\npandas==2.1.4\nscikit-learn==1.6.1\nlightgbm==4.5.0\nopencv-python-headless==4.11.0.86\nray==2.46.0\n')
    env = dict(os.environ, DIST_DIR=str(overlay), VENV_DIR='/tmp/gpu_h4_compare_venv310',
               REPO_DIR=str(REPO), PIP_CONSTRAINT=str(constraints), CUDA='1',
               OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    run(['bash',str(PAYLOAD/'setup.sh'),'train'],OUT/'setup.log',timeout=45*60,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)
    PY = '/tmp/gpu_h4_compare_venv310/bin/python'
    env['PYTHONPATH'] = os.pathsep.join(str(PAYLOAD/p) for p in ('sample','module','helpers'))
    run([PY,'-m','pip','check'],OUT/'pip_check.log',timeout=120,deadline=SMOKE_DEADLINE,env=env)
    run([PY,'-m','pip','freeze'],OUT/'installed_packages.txt',timeout=120,deadline=SMOKE_DEADLINE,env=env)
    state['status']='environment_prepared'
except Exception as exc:
    state.update(status='failed',reason=str(exc))
    raise
finally:
    save(OUT/'summary.json',state)
print('保存先:',OUT)
```

## セル3

```python
try:
    run([PY,str(PAYLOAD/'helpers/environment_check.py'),str(OUT)],OUT/'environment_check.log',
        timeout=300,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)
    run([PY,str(PAYLOAD/'helpers/prepare_pair.py'),str(OUT)],OUT/'prepare_pair.log',
        timeout=120,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)
    for color in ('Blue','Red'):
        run([PY,str(PAYLOAD/'helpers/preflight_compare.py'),str(OUT/'B_h4/training_config.yaml'),color],
            OUT/'B_h4'/('preflight_'+color+'.log'),timeout=600,deadline=SMOKE_DEADLINE,cwd=REPO,env=dict(env,CUDA_VISIBLE_DEVICES=''))
        assert json.loads((OUT/'B_h4'/('preflight_'+color+'.json')).read_text())['status']=='passed'
    state['status']='ready_to_train'
except Exception as exc:
    state.update(status='failed',reason=str(exc));raise
finally:
    save(OUT/'summary.json',state)
```

## セル4

```python
assert state['status']=='ready_to_train'
try:
    for arm in ('A_control','B_h4'):
        if SMOKE_DEADLINE-time.monotonic()<3*3600+20*60+10*60:
            raise TimeoutError('残り時間が不足しています。'+arm+'を短縮実行せず停止します')
        dest=OUT/arm
        state.update(status='training',active_arm=arm);state['arms'][arm]={'status':'training'}
        save(OUT/'summary.json',state)
        process_seconds=run([PY,'-u',str(PAYLOAD/'helpers/launch_compare.py'),str(dest/'training_config.yaml')],
            dest/'training.log',timeout=3*3600+20*60,deadline=SMOKE_DEADLINE-5*60,cwd=REPO,env=env)
        run([PY,str(PAYLOAD/'helpers/verify_arm.py'),str(dest)],dest/'checkpoint_check.log',
            timeout=240,deadline=SMOKE_DEADLINE,cwd=REPO,env=dict(env,CUDA_VISIBLE_DEVICES=''))
        report=json.loads((dest/'checkpoint_check.json').read_text())
        assert report['status']=='passed' and report['reached_target']
        state['arms'][arm]=dict(status='passed',training_process_seconds=process_seconds,checkpoint_check=report)
        save(OUT/'summary.json',state)
    run([PY,str(PAYLOAD/'helpers/verify_pair.py'),str(OUT)],OUT/'comparison_check.log',
        timeout=120,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)
    report=json.loads((OUT/'comparison_check.json').read_text())
    assert report['status']=='passed_pending_recovery'
    state.update(status='passed_pending_recovery',comparison_check=report)
except Exception as exc:
    state.update(status='failed',reason=str(exc));raise
finally:
    state['elapsed_seconds']=time.monotonic()-SMOKE_STARTED
    state['saved_checkpoints']=sorted(str(p.relative_to(OUT)) for p in OUT.glob('*/training/*/policies/checkpoints/Learner-*.pth'))
    save(OUT/'summary.json',state)
    print('結果:',state['status'],'保存先:',OUT)
```
