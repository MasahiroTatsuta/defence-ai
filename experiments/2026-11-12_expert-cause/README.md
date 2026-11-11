# expert集中の原因解析と次案予算

今回の目的は保存原票・重みから集中の仕組みを調べ、次案の全工程予算を設計すること。新規学習は実行しない。
使用中のモデルはAstra。単一モデルで作業し、監視はエラー・完了検知だけにする。

**完了**: CPU614 v1の50原票を全回収し、8軌跡×2経路・256点の診断と独立検査を完了した。
[結果](result.md)、[次案・全工程予算](next_design.md)、[再開先](RESUME.md)、[レビュー成果ZIP票](final_artifact.json)。
新学習/新性能比較は起動していない。全回収済みrunnerを再起動しない。

## 事前固定した診断

旧探索の先頭2 seed、B26/A25両相手・両色の候補8軌跡を選び、得点を使って選別しない。
各軌跡を通常/計測の2通りで全再生し、保存されたaction/NN/hidden/RNGのSHAと一致させる。
敵航跡0/1以上それぞれで最大16フレームを時間順の等間隔位置から選び、次を記録する。

- 初期重みと本学習epoch17/18/19のgate分布。初期〜epoch16の重みは保持されておらず、集中開始時点は特定できない。
- context各群とgate hiddenのtanh飽和、出力bias/weightの変化。
- 内部context群のゼロ化、出力bias/最終層の初期値置換によるgate変化。
- uniform/各expert固定の同一保存状態での行動確率差と、expert同士の有効bin内補正差。
- 解析的Jacobianとautogradの照合。これは実学習時の損失勾配やAdam更新の記録ではない。

初期expert出力が全ゼロなら、actor/行動entropy損失からgateへの勾配はゼロ。
optimizerのweight decayは別であり「gateの重みが一切動かない」とは主張しない。
集中時の他expertへの微分係数はgate重みで小さくなるが、Adamの適応的スケールまで含む学習速度の比例関係ではない。
内部介入は保存状態でのnetwork計算の原因分解に限る。別行動を取った試合の勝敗・得点への因果効果は推定しない。

## 診断予算

CPU1job＋同条件retry1job、各3600秒/全原票16MiB。実装metadata8MiB、review4MiB、計44MiBを精算済みtraining/export余白へ予約。
既使用136,578,046bytes＋44MiBは256MiB以内。GPU追加0、新試合0、新学習0。16GiB/旧GPU22h/元の11月14日期限を維持。
POST前にInput v1/SHA/CPU枠を照合し、保存版全回収・独立検査まで連続script処理する。

事前固定の正本は`panel.json`、`diagnostic_budget.json`。次案は`next_budget.json`、再集計は`analyze.py`。
レビューZIPは重み/提出物を含まず、今回の全50原票・診断コード・集計・予算票を含む。
リポジトリルートへ展開したコピーでも`analyze.py`は相対位置から今回原票を検査できる。
