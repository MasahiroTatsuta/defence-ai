# ===== Original Version =====
# Copyright (c) 2020 DeNA Co., Ltd.
# Licensed under The MIT License [see LICENSE for details]
#
# =====Modified Version =====
# Copyright (c) 2021-2026 Air Systems Research Center, Acquisition, Technology & Logistics Agency(ATLA)
# 
# * Discrete以外のaction_spaceに対応
# * MatchMakerによる行動判断モデルの動的選択に対応
# * Imitationに対応
# * Ape-X型のε-greedyに対応
# * SummaryWriterによるTensorboard形式のログ出力に対応
# * turn_basedな環境に非対応
# * evalモードに非対応
# * モデル内の補助タスク(教師あり/教師なし)に対応
# * ReplayBufferを分離し、優先度付き経験再生を使用可能に
# * rayによる並列化に変更
# * 複数のLearnerを連接可能に
# * agent.pyにおいて温度パラメータによる焼きなましを無効化
# * 学習率を固定化可能に
# * eval_rate(学習用と評価用のエピソードの割合)を固定化可能に

import os
import sys
import yaml
import ray
try:
    from ray._private.ray_constants import NODE_DEFAULT_IP
except ImportError:
    # [local patch, 2026-09-05] NODE_DEFAULT_IP はray>=2.7.0の非公開定数で、
    # このDockerイメージのray(pipで解決した最新版)では削除済み。
    # 単に「未指定時のデフォルトIP=ループバック」を表す値なのでハードコードで代替する。
    # 経緯は docs/decision_log.md 参照。
    NODE_DEFAULT_IP = "127.0.0.1"
from ASRCAISim1.plugins.HandyRLUtility.model import DummyInternalModel
from r8_contest_sample.R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL
from r8_contest_models.R8ContestTwoTeamCombatMatchMaker import R8ContestTwoTeamCombatMatchMaker
from ASRCAISim1.plugins.MatchMaker.TwoTeamCombatMatchMaker import TwoTeamCombatMatchMonitor
from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass

custom_classes={
    # models
    "R8ContestTorchNNSampleForHandyRL": R8ContestTorchNNSampleForHandyRL,
    "DummyInternalModel": DummyInternalModel,
    # match maker
    "R8ContestTwoTeamCombatMatchMaker": R8ContestTwoTeamCombatMatchMaker,
    "TwoTeamCombatMatchMonitor": TwoTeamCombatMatchMonitor,
    # action distribution class getter
    "actionDistributionClassGetter": getActionDistributionClass,
}

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Please set config yaml path.')
        exit(1)
    with open(sys.argv[1]) as f:
        args = yaml.safe_load(f)

    #rayの初期化
    namespace=args.get("ray_args",{}).get("namespace","ASRCAISim1")
    head_ip_address=args.get("ray_args",{}).get("head_ip_address","auto")
    entrypoint_ip_address=args.get("ray_args",{}).get("entrypoint_ip_address",NODE_DEFAULT_IP)
    # [local patch, 2026-09-05] runtime_envでPYTHONPATHを明示的に全ワーカーへ配布する。
    # r8_contest_sample等はpipインストールされたパッケージではなくPYTHONPATH経由で読み込む
    # ローカルプラグインのため、rayが生成するLearner/Worker等の別プロセスにはこの環境変数が
    # 自動継承されず、"XXX is not registered as a class name in the Factory"エラーになる。
    # 経緯は docs/decision_log.md 参照。
    _runtime_env={"env_vars": {"PYTHONPATH": os.environ.get("PYTHONPATH", "")}}
    try:
        ray.init(address=head_ip_address,namespace=namespace,_node_ip_address=entrypoint_ip_address,include_dashboard=False,runtime_env=_runtime_env)
    except:
        print("Warning: Failed to init with the given head_ip_address. A new cluster will be launched instead.")
        # [local patch, 2026-09-05] include_dashboard=False: このDockerイメージはprotobufを
        # 3.20.3へダウングレードしているため、rayのdashboardモジュール(新しいprotobuf runtime_version
        # APIを要求)がcrashしてray.initがタイムアウトする。ダッシュボードは学習に必須ではないため無効化。
        # 経緯は docs/decision_log.md 参照。
        ray.init(namespace=namespace,_node_ip_address=entrypoint_ip_address,include_dashboard=False,runtime_env=_runtime_env)
    node_ip_address=ray._private.services.get_node_ip_address()
    if not "ray_args" in args:
        args["ray_args"]={}
    args["ray_args"].update({
        "namespace": namespace,
        "head_ip_address": head_ip_address,
        "entrypoint_ip_address": entrypoint_ip_address,
        "node_ip_address": node_ip_address,
    })

    args["custom_classes"] = custom_classes
    args["teams"] = args['match_maker_args'].get('teams',['Blue','Red'])

    #環境の設定(yamlで指定できないもの)
    import os
    cwd=os.getcwd()
    args["env_args"]["env_config"]["cwd"]=cwd
    _extra_pythonpath = os.environ.get("PYTHONPATH", "")
    def importer():
        #バックグラウンドで走るSimulationManager用の追加初期化関数。
        # [local patch, 2026-09-05] rayが生成するLearner/Worker等の別プロセスは、
        # 既にPythonインタプリタが起動済みの状態で使い回されるため、runtime_env経由で
        # 環境変数PYTHONPATHを渡すだけではsys.pathに反映されない(sys.pathはインタプリタ
        # 起動時に一度だけPYTHONPATHから構築されるため)。このフックはワーカー内で
        # SimulationManager初期化前に呼ばれるので、ここで直接sys.pathへ追加し、
        # r8_contest_sample(Reward/Agent等のFactory登録元)を明示的にimportする。
        # 経緯は docs/decision_log.md 参照。
        import sys
        for _p in _extra_pythonpath.split(os.pathsep):
            if _p and _p not in sys.path:
                sys.path.insert(0, _p)
        import r8_contest_sample  # noqa: F401
    args["env_args"]["env_config"]["additionalInitializer"]=importer

    from handyrl.train import train_main as main
    main(args)
