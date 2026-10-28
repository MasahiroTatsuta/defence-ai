# O1予算・Input確認と初回GPU疎通（2026-10-28）

初回GPU疎通458v1は初期重み照合で失敗した。実固定batch検査には未到達。
全投入版を終端・全回収・独立照合・GPU精算まで完了し、実行中/回収待ち/未精算予約は0。
原因を修正した未公開候補と回帰80件を用意したが、全工程8hを保つと再疎通の最低予約に不足するため再POSTを停止した。
本学習・性能採用・提出ZIP変更は行っていない。

## 予算とInput

起動前GETでGPU既消費791.355秒/週108000秒、予約0、実行中0、空き約28.99GiBを確認。
旧4版は独立全回収/精算済みで、旧ルート＋今回ルートのPOST台帳を合算する構成にした。
疎通2808秒＋後続本学習25200秒＋既消費791.355秒＝28799.355秒/28800秒で予約可能だった。
Dataset `masahirotatsuta/asrc-simulator-dist` v1/private、固定GPU imageとT4を照合。
旧STOPを保存し、新しい再開条件票で今回のsources/smokeだけを許可。
prepareはmainを拒否し、controllerもsmoke後に停止する構成で3回帰に合格した。

新Input457v1を公開し、全出力663016bytesと100 source member、保存4セル、全SHAを検査してから458をPOST。
458v1のT4/private/internet/固定image/Dataset/Input270・401・457をGETで照合。
2026-10-28 11:44:16 UTCの保存版OUTで実開始を確認。
修正済みRUNTIME/OUT/receiptの環境検査は通過し、配布1.1.0、指定各依存、CUDA backward、315有限tensor、R0重みSHAを実確認。
CUDA数値自己検査も通過した。

## 失敗と原因

Ctrainの`PoolLearner.ready()`で`initial tensor differs: dummy_entity`。
`PoolStrictModel`生成時は`POOL_C0_WEIGHT`経由で固定R0をロードしているが、
元Learner初期化がMatchMakerの`policy_config.Learner.initial_weight`を再ロードする。
この設定が旧`{RUNTIME}/repo/C0/model.pth`のままで、R0をC0へ上書きしていた。
照合条件を緩めたりdummy_entityを除外したりせず、誤った再ロード経路を修正する。

失敗はrelease前。barrier/episode/optimizer_stepsの出力なし、実試合0・Learner実学習更新0。
O1群・固定batch検査・本学習へ進んでいない。自己検査の診断用更新は実学習更新に加算しない。
全2版81原票5365631bytes、各inventory/metadata/保存4セル/全bytes・SHAを独立再監査した。
GPU使用は今回571.421秒、旧失敗込み1362.776秒。quota_finalと原票のSHAで精算し、ローカル未精算lease0/API予約0を確認。

## 原因修正と回帰

別名`../2026-10-28_o1-initial-weight-repair/`に101 memberの候補を作成。
前回100件から変更はsmoke/main×Ctrain/O1の4設定とrun_nativeの5件、95件不変。
4設定はLearner初期参照だけを`{RUNTIME}/initial/model.pth`へ変更。
起動前に同じ経路を要求する純粋helperを1件追加し、run_nativeから実行前に検証する。
固定C0相手・train/ReplayBuffer/Generator/モデル/重み原本・全seed・学習係数・採否条件を維持。
元のprepare/checks/run_nativeにも同じ修正と検査を加え、再生成時に旧参照が復活する経路を修正した。
今回の公開Input/実行コード・旧原票/旧チェック票は保持した。

実Learner __init__から抽出した重み再ロードのASTをスタブで実行し、旧C0上書きと修正R0維持を再現。
新9件＋初回範囲3件＋従来68件＝80件合格。NN/Ray/ASRCをMacで起動していない。
候補生成の最初のローカル試行はインストール済み一時sourceの読み取り専用属性で失敗し、
一時変更対象だけを所有者書込可として再作成した。原本・配布Inputの属性やbytesは変更していない。
最初の差分テストでは自動生成source_manifestも変更として数えたため失敗し、
manifestと実sourceの差を分けて検査して再合格。GPU失敗と混同しない。
候補は未公開・native未確認であり、次回は新hostチェック票との整合が必要。

## 再投入の停止理由と再開先

1362.776＋最低疎通2400＋後続25200＝28962.776秒で、研究上限28800秒を162.776秒超える。
残せる疎通予約は最大2237秒。現在の最低2400秒を下げず、再試行を拒否した。
`STOP_NEW_POSTS.json`に記録。旧停止票も残し、追加POST/本学習は0。
週GPU枠が残っていることを研究上限の拡大根拠にしない。

次は全工程予算の再設計が必要。今回の失敗消費を含め、既定の本学習各3h・4完走32更新・
固定batch検査・回収/独立検査を保つ予約案を具体化してから再開する。
新たな実行ルートでは旧through-zip＋今回gpu-first＋新ルートの台帳/精算をすべて集計する。
修正版Inputの新公開版と新チェック票を作り、ライブquota/実行枠/Dataset/容量/STOP条件を再確認する。
今回の候補を実GPU合格として扱わない。

監視は30秒controller/60秒GET/SSE/300秒無応答検出を継続した。
応答は継続し、無応答再POST0・DNSエラー0。全watch/SSE/検出/controller/caffeinateは終了。
スクリプト監視とCodexの原因調査/修正を併用し、モデルへのログは段階変化と新エラー中心に絞った。
