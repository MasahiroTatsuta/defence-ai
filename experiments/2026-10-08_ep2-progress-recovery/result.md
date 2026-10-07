# EP2修正版の196〜198を回収、Python統一の実完走を確認

2026-10-08 00:06:42 JSTのGETで196/197/198 v1はcomplete、199 v1はrunning。自動回収済みの新6戦を今回の固定対象とし、全447原本（成果物429＋API18）/113,264,417 bytesと全1,100消費源のサイズ/SHAを照合した。実版/4セル/固定image/CPU/Private/offline/Input版/全出力一覧/ログが一致、原archiveは不変。ライブmetadataのlastRunTimeだけが変わっており、新snapshotへ保存して元metadataを上書きしていない。

## 修正の実確認

最初196（kernel137498333）では、前回195で止まったseed26100611・Blue・BenchMark・通常A_reference→EP2_readonlyの2戦を完走。全1,504 NN、同CPU対、元174 Aの全ストリーム/物理/観測/行動/weapon/RNG/結果、411秒固定入力を照合成功。試合後チェック2回と対比較1回はすべて実Kaggleの固定/tmp/defence_submission_venv310/bin/python・Python3.10.12で成功した。全readonly判断も厳密算術で一致し、630秒の旧1bit差を通過させるための許容差や規則変更は加えていない。

197（kernel137500264）と198（kernel137500323）もcomplete、各2戦の全NN/同CPU/元A/固定分類を独立再検査して保存報告と一致。196〜198の全9 checker workerがPython3.10.12、CPU affinity[0,1,2,3]、要求/応答/ログ/helper SHAと順序の拘束、原票再計算に合格。

| Notebook v1 | 条件 | 新戦数 | NN検査数 | 同CPU固定分類 |
|---|---|---:|---:|---|
| 196 | seed26100611 Blue / BenchMark | 2 | 1,504 | changed_Blue_BenchMark |
| 197 | seed26100611 Red / H4 | 2 | 2,216 | changed_Red_H4 |
| 198 | seed26100612 Red / BenchMark | 2 | 824 | changed_Red_BenchMark |

新6戦のvalidatorは全success、対戦エラー0・新Notebook失敗0。全4,544 NNを検査。readonlyの標的変更提案は計7、実行動変更0、各対の全試合が同一。読取り診断のスコアを強さの比較や新性能へ加えない。

行動合計（team action＋candidate adapter、cold load込み）最大0.631134365秒、対戦RSS最大954,200,064bytes＝0.888668060 GiB、3秒/7.5 GiB未満。checker自身の最大時間6.537480404秒・RSS137,523,200bytes＝0.128078461 GiB、600秒/7.5 GiB未満。checker時間は対戦行動時間とは別記録。

## 受入と現在の自動実行

正式継承4＋新6＝10/24診断。読取り10/12、実動作0/12、性能0/160。継承4のNN3,418を加えた正式10戦のNNは7,962。旧195 error/失敗1/原本/lockを保持し、旧195の2戦は正式診断や性能へ加えない。新キャンペーンの失敗0を旧失敗の消去とは扱わない。

GET時点で199 v1/kernel137501896はrunning、実コード/image/設定/版を照合。監視PID94550・caffeinate PID94551は生存、回収待ち/失敗なし。199は読取りの残るBlue/H4同CPU1対。全原票合格で正式読取り12後に200の最初動作1対単独、合格後201〜205、全24診断/8観測分類/未観測死亡fixture/runtime guard後のみ206〜225の元160比較へ進む。最大2系統、失敗時は新規停止・他系統回収、ネットワーク再開は同保存版GETのみ。

今回の回収コードからPOST/実対戦/forward/学習の追加は0。199は前回から稼働中の既存監視が合格ゲートを満たして自動開始した。GET所有一覧時点の作成済みは196〜199、200〜225は未作成。これはその時点の進捗であり、監視は継続する。Agent/L50/ZIP/元規則/NN/制限/統計条件は不変。no_candidate_selected・not_evaluable・自動採用なし、性能改善/独立追試/最終提出条件は未確認。

## 次の回収

199の完走・原票と、その後200の最初動作1対を確認する。runningを完走や実動作成功に変換しない。改善判定は正式24診断後の新20seedの160性能比較から、主H4対応差/SE・正2SE/SE>0・相手/陣営悪化なしを満たした場合も独立追試候補まで。追試26100730〜49は未開始。全段階合格時の予定最終は225 v1。

追加Save Versionは不要。監視終了・他系統回収までMacの電源・通信を維持し、蓋を開いておく。[実行と停止方法](../2026-10-07_ep2-checker-resumption/README.md)。ローカルは保存値/bytesの照合のみ、実ASRC/Ray/torch/pickle実行なし。
