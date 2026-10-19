# 項目別報酬の分析とR0/R1実装（2026-10-19）

**今回のD0では、pAliveより前進ピーク報酬の寄与が大きかった。事前設計どおり、まず報酬側advantageを方策へ足す経路だけを切り分けるR1を実装した。強さの改善や勾配対立はまだ未確認。**

## 原票から分かったこと

285/286保存版の全392原票・26,803,273 bytesをSHA/サイズで再照合。詳細4戦だけを集計し、25,125項目配賦がcallback/Managerの返却報酬を再構成することを確認した。未返却の項目0。通常/詳細8戦を8性能標本とは数えない。

以下は注目側C0の学習対象4機に返された**1機平均**。固定seed26110100、相手2種類×赤青の記述値で、勝敗は公式validation_resultsのwin/lossを読む。

| 相手・C0陣営 | 結果 | 全報酬総量 | 前進ピークpLine | 探知pDetect | 終了時生存pAlive | native zero_sum | 観測系列G0 |
|---|---|---:|---:|---:|---:|---:|---:|
| H4・赤 | 勝 | 4.4854 | 2.1529 | 0.5325 | 0.2000 | 0 | 2.7512 |
| H4・青 | 敗 | 1.7681 | 2.1169 | 0.3262 | 0.2000 | −1.2000 | 1.4361 |
| 固定C0・赤 | 勝 | 4.0337 | 2.1839 | 0.2748 | 0.2000 | 0 | 2.5167 |
| 固定C0・青 | 敗 | 1.0023 | 1.7879 | 0.1644 | 0.2000 | −1.2000 | 0.9966 |

全16の注目側agent系列で総量は正。表以外にbite、撃墜加点、native hit等があり、全内訳は [terms.csv](analysis/terms.csv)。負の項目もあるため、表の各正項目を総量に対する「割合」とは呼ばない。

実測版とSHA一致する報酬コードでは `pLineAsPeak=true`。最高到達点の更新だけを加点し、その後の後退で同じ項目を減点しない。またpAlive=0.2は毎stepの生存点ではなく、終了時に生存・帰還可能な機へ付く。この4条件ではいずれも1機平均0.2だった。したがって「生き残るだけの報酬が主因」としてpAliveだけを消す根拠はない。**最高到達点の加点を含む報酬経路と勝敗経路の関係**を先に調べる優先度が高い。

これは報酬総量の観察であり、正の報酬が誤学習を意味するわけではない。advantageはCritic/TD/UPGO/rho/maskを通る。固定C0同型の赤青を独立した学習法の試行とも扱わない。未知相手や首位2000超との差を埋める効果は未測定。

G0は各agentに実際に返された順序にγ=0.997を掛けた高精度Decimalの記述値。秒数で再割引せず、未返却stepや死亡後を0で埋めない。実学習のfloat32 return、burn-in付きbatch、TD/UPGO advantageの再現ではない。全agent/model/項目の割引和も保存した。[summary.json](analysis/summary.json) / [agents.csv](analysis/agents.csv)。

## 実装したもの

- [reward_factor.py](reward_factor.py)：R0の演算順を保持し、R1だけreturn側の加算を除外。両headの有限性・係数0/1・模倣データなしを検査。疎通の正常batchを保存。
- [prepare.py](prepare.py)：実GPU270の原本SHA固定、75 runtimeファイル＋bindingの検査/別コピー、両群の設定生成。内部arm=Bと固定相手周期を保持し、共通のreplay seedを明示。
- [gpu_verify.py](gpu_verify.py) / [run_smoke.py](run_smoke.py)：Kaggle指定環境向けの実batch損失/勾配/Adam/priority照合と各4戦/32更新の疎通手順。本学習を自動開始しない。
- [compare_scores.py](compare_scores.py)：固定カード・seed単位SE・段階別通過条件・欠損/エラー/制限違反拒否の集計器。回収器との監査接続は未完了。

相手選択の内部名、replay seed、疎通から本学習へ重みを持ち越さないことを重点確認した。係数以外の両群差を禁止し、既定の1770カード・採否境界を維持する。[実装・公平設計・未接続部分](design_review.md)。

## 検証と次の境界

`python3 -B experiments/2026-10-19_reward-r1/test_reward_r1.py`：stdlib/stub/ASTの27件合格。原票全SHAと項目再構成、元compose_losses不変・compute_lossの1右辺差、実相手選択の4周期、両群設定差、replay seed、1770カードの集計、SE0/色別悪化/欠損/NaN/制限の拒否を検査した。GPU/nativeの処理はローカルで拒否し、torch/Rayのimport・モデルロード0。

**未実行**：実GPUの固定batch照合、CUDA故障注入、両群8疎通、R0/R1本学習、CPU性能比較、提出。native成功や性能改善を宣言しない。まず固定環境のlive Input/image/GPU残量と実行回収bindingを確認し、Kaggle疎通を起動から全回収・独立監査まで行う。その後に8時間予算/同UUID/checkpoint選択を接続した本学習、CPU計時ゲート/24疎通へ進む。現時点の実行中・監視・回収待ちは0。
