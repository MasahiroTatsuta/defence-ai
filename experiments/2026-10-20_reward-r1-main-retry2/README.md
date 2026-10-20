# replay所有者寿命の修正と本学習の再実行

失敗原本を373d44d5へ保存後、retry1のソースを複製。pool_hooks.PoolLearner.releaseで生成worker actor handleをtupleで保持し、元notifyWorkerShutdownのpop後も所有者が生存するようにした。feedの非同期順序・学習式・重み・seed・各3h・保存境界は不変。保持は同じLearner/Ray processの終了までで、次armへ持ち越さない。

新8疎通は最大1800秒のまま、実時間上限をmin(1800, 残時間−PAIR_MINIMUM)とする。本学習2群/ready/drain/CPU検査23700秒と最後60秒を先に予約し、疎通の8完走/各32更新/GPU固定batch/全CPU検査を期限までにすべて要求する。時間不足の部分疎通や失敗を合格へ変換しない。累計8h・各3hを維持する。

元release/notifyWorkerShutdownの実ASTで所有者の早期消滅を再現し、修正版の保持・Learner破棄時の解放をweakrefで検査する。実Ray/nativeでの証明は今回のKaggle疎通・全replay回収による。ローカルではstdlib/stub/ASTのみ。

手順: check_live→build→verify_local→commit→launch.py preflight→execution commit→launch.py push一度→watch.py。最新はresult.md/watch_state.json/live/state.json/job01回収票。全回収・独立監査前に成功認定しない。

Ray2.46.0の[actor handle寿命](https://github.com/ray-project/ray/blob/ray-2.46.0/doc/source/ray-core/actors/terminating-actors.rst)と[ObjectRef所有者の故障](https://github.com/ray-project/ray/blob/ray-2.46.0/doc/source/ray-core/fault_tolerance/objects.rst)も失敗ログ/実コードの解釈と整合する。
