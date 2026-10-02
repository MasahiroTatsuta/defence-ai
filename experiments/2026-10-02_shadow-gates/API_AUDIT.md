# 計測に使うAPIと副作用の確認

対象は保存版4で実際に評価されたL50のAgentと、同梱CPU環境。Agent・重み・報酬・依存版を変更しない診断を準備した。参照原票・コード・入力・新計測コードのSHAは [manifest.json](manifest.json) に固定している。

## 分かったこと

1. **全標的の距離指標は観測生成時に計算されている。** 実行Agentの `makeObs` 1132付近、`makeFriendEnemyRelativeStateObservation` 1692〜1703行で、自機・友機と各観測航跡のRNorm等を計算する。新計測は自機のMotionStateで呼ばれた元の `calcRNorm` の戻り値を記録する。float32の観測配列へ丸める前のdoubleを使い、追加の距離API呼出は0。
2. **targetのaction_maskは射撃可能性のマスクではない。** 同Agent 1708〜1739行は「現在観測リストにあるか」をマスクする。距離・間隔・承認待ち・同時弾数を通るとは限らない。
3. **発射可否の読み取りは候補ごとに必要。** [Fighter.cpp](../../simulator/src/Fighter.cpp:534) の `isLaunchableAt` は残弾、WeaponController、HumanInterventionの条件を照会する。WeaponController 1032〜1055行、HumanIntervention 965〜970行は、確認したソースでは履歴登録・発射・乱数呼出を行わない。自機アクセサから現在観測の各Track3Dに最大5回照会する。
4. **通常のdeployを候補ごとに再実行してはいけない。** Agent 1854〜1858行で未登録標的の `lastShotTimes` をepochで初期化し、Fire指令時に時刻を更新する。計測は存在確認と読み取りのみ、未登録なら元と同じepochとの差を計算する。intervalは標的別。
5. **射撃指令には承認段階がある。** [Fighter.cpp](../../simulator/src/Fighter.cpp:971) のHumanInterventionは指令をキューへ登録し、delay後の条件で承認する。さらにWeaponController 1067〜1083行では `isTracking` と発射可否を再確認する。AgentのFireが実発射を保証するわけではない。

C01 L50の実 `initial_config.json` はRedF1/2/3/4の承認delayが5/4/1/3秒、モデルのcapacity=1・cooldown=.999・control interval=1秒。290−285=5、385−381=4、433−432=1、327−324=3秒の近接指令対応と整合する。ただし指令IDを取得した照合ではなく、未発射指令の原因は未確定。

参照Agent: `experiments/2026-09-30_b42-l50-fresh/recovered/cpu_b42_l50_p4_20261001T003312Z_6c3406/payload/eval/SubmissionAgent/R8ContestPyAgentSample01.py`。

## source確認と実環境確認の区別

FighterのAPIはC++でvirtualであり、型のconst宣言だけから副作用なしとは断言しない。ローカルの配布ソースと、実行wheelの実装が完全一致したことも未証明。現在確認したR8ContestMassPointFighterのソースにはこの射撃getterの独自overrideはない。

距離については追加API呼出自体を避ける。発射可否の追加読み取りについては、射撃履歴・Python/NumPy/Torch RNGの変化を検出し、全4条件で保存原票と通常/計測ログが一致することをKaggleで確認する。不一致を「計測だから問題ない」として進めない。これもすべての内部状態の形式的な証明ではなく、この固定診断の実行結果による確認。

## 診断の実装範囲

- 実行AgentファイルのSHA、重みSHAは通常/計測で同一。診断プロセス内だけで、従来の読取りログに追加のtapを設定する。
- 既存の観測・policy・deploy・controlの呼出回数や行動は増やさない。代替targetを選択せず、NN/LSTMを追加更新しない。
- 追加計測は独立したJSONL/CSVへ保存。座標IDの正規化も別の記録器にし、既存decisionの正規化順を変えない。
- 真値の機体名・種類を射撃判断の入力へ追加しない。観測TrackのUUIDは既存ログとの照合用に記録する。
- HumanInterventionの `recognizedShotCommands` とcapacity、Fighterのtrack/commands/nextMslは公開getterで読む。承認時刻や公式指令IDを捏造しない。キューは3秒サンプルであり、連続した内部イベント列とは区別する。
- 計測・キュー記録のRNG変化、射撃履歴変更、非有限値、キャッシュ欠損、追加計測の上限超過で停止する。

実Kaggleのこの計測は未実行。軽量テストは [verification.json](verification.json) に記録し、提出互換性の確認として扱わない。
