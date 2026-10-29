# v1.1.0暫定ルールの受領・静的点検

ユーザー提示の運営告知をnotice.mdへ保存した。公式の大会案内とそこからリンクされるSIGNATEページは確認したが、SIGNATE本文は公開取得できず、当該告知のURL・発表日時・改訂履歴は独立照合できなかった。今回の暫定ルールは提示文に基づく。これは運営による適合認定ではない。

## 提出用R0と凍結Source475

実提出ZIP learnerr0_e30_20261029_ready.zip（SHA62b9283d…77ee13）と、本学習中のSource475（SHAfd861f3a…f12e）のR8ContestPyAgentSample01.pyは同じbytes/SHA。Source内C0のAgentも同一。H4のAgentも手動・ASTで参照箇所を確認した。

- 敵3D情報は自機/味方の観測 /sensor/track、敵2D情報は味方の /sensor/irst/track、敵ミサイル情報は /sensor/mws/track から取得。
- 味方情報はparent.observablesと /shared/fighter、味方ミサイル情報は味方観測 /weapon/missiles から取得。
- 使用Agentのmanager呼出しはgetTime/getElapsedTime/getEpoch/getRuler。時刻とRulerの公開observablesを使用し、getAssets/getAsset/getAgents/getAgent等による敵内部オブジェクト検索は見つからない。
- configのuse_enemy_position=trueは観測されたTrack3D.posの入力指定であり、それ自体が敵真値を直接取得する指定ではない。calcRNormEも手元C++では観測Trackの位置/速度とparent側getRmaxで推定し、敵内部の実ミサイル諸元を取得していない。
- Track3D.truthは配布Track.hではUUID。Agent内では観測Trackの同一性と射撃間隔の辞書キーに使い、敵内部オブジェクトの逆引きに使っていない。IRSTの2D観測にはtruthを入力しない。

## IRSTの順序

extractEnemyObservablesは自機・味方のセンサ航跡を読み、観測角度でsortTrack2DByAngleする。NN用allIRSTも観測した角度で並べ直す。makeEnemy2DObservationが渡すのは観測原点・方向・角速度。元の配列の何番目かを機種/敵味方IDと対応付ける処理は見つからない。学習済みNNの順序への感度自体は今回測定しておらず、影響0とは主張しない。

## 無効な同梱機能と学習環境側

PyVirtualSimulatorSample.pyは同梱されているが、実agent_config.jsonでuse_virtual_simulator=false。現在使っている機能と同一視しない。今回ZIPから削除・変更はしない。

終局得点計測TerminalScoreProbeにはmanager.getAssetsとHitイベント等の内部参照がある。これは外部の学習/計測Environmentにあり、提出ZIPの13ファイルには含まれない。ProbedEnvironmentはobservation/makeObsを上書きせず、通常stepの返却値をそのまま返す。終局後に公式S/Uを再計算し、O1_rawはepisodeのoutcomeだけを学習目標として置換する。敵位置などをNN観測へ追加する経路は確認していない。

ただし、告知が提出Agentの行動判断に加えて学習環境の終局報酬計算・記録器の内部参照まで禁止するかは原文だけでは確定できない。運営の例外許可を得たとは扱わない。将来提出コードへこれらの計測器を同梱しないことを保持する。

## 継続と更新時の扱い

今回の静的確認では提出Agentに明示的な観測外取得・IRST順序によるID照合は見つからず、凍結済み本学習のSource/設定/seed/重みを途中変更しない。監視・全回収を継続する。投稿操作はしない。

第3項の旋回差は提示文ではユース部門が対象。本プロジェクトはオープン部門であり、この情報だけで左右操舵を変更しない。

新シミュレータ公開後はInput版/wheel/mission/配布Agent/観測仕様を照合し、まず既存重みの互換・行動時間/メモリ・CPU/offline疎通を確認する。必要な性能比較は同じ新versionの対照同士で行い、旧versionのSEや試合数と混ぜない。IRST順序変更の影響は固定重みで測ってから、必要に応じて新version再学習を判断する。新versionへの切替・再学習は今回未実施。

## 記録

監査結果はaudit.json、再検査はaudit.py（stdlibのみ）。MacでML/native/Rayは起動していない。提出Agent/重み/本学習Source変更0、新GPU/対戦/投稿0。今回の作業は実行中本学習とは別の読み取り点検であり、監視の定期モデル呼出しを追加していない。

参考コード: simulator/include/Track.h:40、simulator/user_plugins/BasicAgentUtility/src/util/MissileRangeUtility.cpp。公式案内 https://www.mod.go.jp/atla/kousouken/aichall_the5th.html は大会の5vs5/護衛対象撃墜という目的の確認先であり、この暫定ルールの告知原本ではない。
