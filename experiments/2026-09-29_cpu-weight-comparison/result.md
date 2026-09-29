# CPU固定重み比較の準備（2026-09-29）

変更前を `f4e87ab` へ保存。CPU比較Notebook・貼付4セル・3重み入力ZIPを作成した。
**ローカル軽量検証は成功、Kaggleは未実行。新重みの性能改善・CPU提出制限への適合は未確認。**
実行手順は [plan.md](plan.md)。推奨Notebook名はdefence-ai8。

## 固定した重みと実験条件

| 候補 | 元Output | SHA-256 |
|---|---|---|
| L50（現行） | defence-ai2 保存版4 | `0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d` |
| A26（対照） | defence-ai7 保存版1 | `e0218208c09383d53b2b5145a6df14faf7497f704915309b862a462f0d4ac0d8` |
| B42（H4混合） | defence-ai7 保存版2 | `22da0d2b3ae24da6206f4658d2fbee7e3c94a082070be770ede5a014eeff1a33` |

同Notebookの複数保存版にあるA/Bの混同を避けるため、ローカル回収済み原本から3重みを一つの入力ZIPにした。
`checkpoints/2026-09-29_cpu-weight-comparison/cpu_weight_candidates_20260929.zip`（11,861,262 bytes）。
来歴・個別SHAは [weight_manifest.json](weight_manifest.json)、ZIP/全helper/元セルSHA・対戦順は [manifest.json](manifest.json)。
同じ入力からZIP/Notebookを再現可能。ZIP本体はGit対象外で、提出用ZIPではない。
ユーザーがPrivate Datasetへアップロードし、defence-ai4保存版2 Outputと共にInputへ追加する。
Kaggle APIの読取りで、defence-ai4の最新保存版が2であることを当日再確認した。

過去に完走したオフラインCPU復元セルとdefence-ai5保存版8の計測ソースをそのまま使用する。
全候補で計測variant A（戦術変更なし）。各試合の新しい子プロセスで同じSubmissionAgentをロードし、
作業コピーのmodel.pth/checkpoint.jsonだけを交換。基準L50では両ファイルを含め提出候補全ファイルとバイト一致。
重み・設定・評価ソース・helperを前後で照合し、試合ごとにagent_manifestとactive_checkpointを保存する。

H4/BenchMark×赤青×3候補で疎通12戦、通過後に未使用seed10個の本評価120戦。合計132戦、上限8時間。
同じseed/相手/陣営の3候補で乱数初期状態・初期配置・全設定一致を検査（44組）。候補の順序は循環する。
3秒/7.5 GiB・CPU最大4・Internet Offを維持。最初のモデルロードを時間計測に含め、予熱やタイムアウト再試行はしない。
全試合の物理/判断ログと例外詳細を保存し、途中失敗でもsummary/analysisを残す。

平均スコア/SE/勝敗/陣営別値を出し、主比較H4のA−L50/B−L50は各seedの赤青平均10単位で対応差とSEを計算する。
BenchMark・陣営別の明確な悪化を確認、B−Aは探索的に報告する。疎通を性能集計に含めない。
欠損/重複/不正値/エラー/初期条件不一致は選定不可。2 SE以上の改善でも回収照合・独立追試が必要で自動採用しない。
AとBの学習時間/診断負荷は異なるため、混合手法そのものの同時間効果は分離できない。

## 検証結果と限界

`.venv/bin/python experiments/2026-09-29_cpu-weight-comparison/verify_local.py` 成功。

- ZIP入力と展開済み入力、SHA/来歴不一致・破損拒否、L50へ戻した際の全ファイル一致。
- 既存の赤青原本ログに対する結果/物理/判断チェック、反復との初期条件一致。
- 対戦をスタブにした4セル/132戦の順序、12戦疎通ゲート、相手/陣営/重みと厳格な制限値。
- 疎通・本評価の失敗、初期条件不一致、予算不足、helper/重み改変、NaN、ちょうど3秒の8停止経路と結果保持。
- 手計算に対応するseed単位SE、疎通除外、欠損/重複/重み違い/エラー等で判定保留、BenchMark悪化時の選定停止。
- 生成Notebookと貼付セルの一致、ZIP/設定の再生成一致。

実torch/Ray/ASRC/TensorFlowをローカルでは起動していない。fixtureはCPU実対戦・時間/メモリ制限の保証ではない。
既知のTensorFlow依存metadata矛盾2件は以前の環境検査を維持し、追加の不一致を拒否する。
GPU学習のNaN原因は未確定であり、今回のCPU準備を原因解消とはしない。
固定Learner-50と提出ZIP（SHA `a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54`）は維持。
