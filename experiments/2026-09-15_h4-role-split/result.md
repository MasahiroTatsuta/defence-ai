# H-4最小試作：外周2機＋中央2機

状態：初回400戦を完走し、2026-09-15に回収・検証済み。H4は改善候補、独立追試待ち。

- A：現行RuleBasedV1（アタッカー3＋ディフェンダー1）
- B：1・4号機が陣営座標(x=-40,y=±90)kmを経由し、敵護衛対象機の推定航跡へ進出。
  2・3号機は既存アタッカーの判断を維持する。番号で経路を割り当てるため、初期位置の左右での選抜ではない。
- 外周組は射程包絡線のみを理由とする後退とクランクを進出へ置換。MWSへの回避、場外対策、射撃しきい値、18km指定は維持。
- 囮として相手を引きつける効果やレーダを避けられることは未確認。これはH-4全体の完全再現ではなく最小試作。
- 各条件Red100＋Blue100＝200戦、合計400戦。別途4戦の疎通確認は本集計から除外。
- 差は新しく測ったB−Aで計算。独立ランダム試合であり同一seedのペア比較ではない。
- 差が2 SE以上の改善なら独立追試へ。2 SE未満なら現行維持。部分エラー、NaN、欠損、件数不足は判定を停止。
- 所要は過去の24秒/戦から約2.7時間＋セットアップ・疎通で約3時間が目安。環境・試合展開で変動。

Kaggle設定：Accelerator=None (CPU)、Internet=On、Dataset=masahirotatsuta/asrc-simulator-dist、
Secret=GITHUB_TOKEN。既存Notebookの古い対戦・掃引セルと一緒に実行しない。
このNotebookの全4セルをSave & Run Allで実行する。通常の対戦比較用であり、オフラインの提出最終検証ではない。
結果は/kaggle/working/h4_<実行日時>_<識別子>/。comparison.jsonとA_current.json・B_h4.json、manifest.jsonを回収する。
疎通4戦のログはpreflight/にある。1試合の進出状況は診断用で、到達率改善の証拠とは扱わない。
今回の対戦はRLを起動しない。RL再開前のDataset更新は別の未完了作業として残る。

## 作成時の検証

- 既存Policyテストを利用した新方策の8テストメソッド（内部で複数ケース）を通過。
- 中央2機の現行挙動との一致、左右の経路、経由点の状態分離、射撃とMWS・場外優先を確認。
- 集計の部分失敗・NaN・結果欠損・陣営数不足の拒否を確認。
- NotebookのPython全4セルの構文を確認。Kaggle・ASRCAISim1での実行結果はまだない。
- Agentの既存ファイルは変更せず、コミットb3c14b05988a569fe5671848853b865ae93768b3の基準を保持。

## 実行後に記録すること

実行日時、Notebook保存版、manifest.json、比較結果、対戦エラー数、判断と理由。
改善候補でも一度の結果だけで現行へ反映しない。今回のBは役割・経路・進路優先の組合せなので、
改善しても単一要因の効果とは断定しない。悪化してもH-4全体を否定したことにはならない。

## ファイル

- `h4_policy.py`: 試作Policy（Notebookが複製パッケージの__init__.pyとして配置）。
- `prepare_cell.py` / `evaluate_cell.py`: セルの原稿。prepare_cell.pyはH4_SOURCE埋込前のテンプレート。
- `test_experiment.py`: ローカル検証。
- `kaggle_nb/notebooks/h4_role_split.ipynb`: 全セル入りの実行用Notebook。
- `kaggle_nb/notebooks/h4_role_split_cells.md`: 貼り付け用の全セル。


## 2026-09-15: 初回Kaggle実行の疎通ログ保存エラーと修正

ユーザー提供ログ：run=h4_20260914T182524Z_a7efbb。
環境構築・AのRed/Blue疎通は通過。BのRed対戦は終了したが、ログのjson.dumpで
`TypeError: Object of type int64 is not JSON serializable` となり停止。BのBlue疎通と400戦の比較は未実行。

原因はH4Policyの外側組がDiscrete.n（NumPy整数）をそのまま使い、行動値にnp.int64を返したこと。
基底RoleBasedPolicyでは既にint(n)に変換していたが、新規分岐で省略した。
従来のローカルテストのDiscreteスタブはPython intだったため見逃した。

修正：H4のturn/speed/alt計算でint(n)を使う。シミュレータやJSONエンコーダは変更せず、
--make-log 1の疎通も維持する。np.int32/np.int64の行動空間サイズでエラーを再現した回帰テストは
修正後通過（全9テスト）。配布Notebookと貼付セルを更新し、実物のgymnasium.spaces.Discreteで
行動値のJSON化を対戦前に確認するガードを追加した。全4セルの構文確認済み。
修正後のKaggle対戦は未実行。再実行は新しいrunとして疎通4戦から行う。


## 2026-09-15: 完走結果を回収

Kaggle `masahirotatsuta/defence-ai` の取得時保存版23。
run=`h4_20260914T184301Z_60bdcb`（先の失敗run `h4_20260914T182524Z_a7efbb` と別）。
取得したNotebook・stdout・manifestのrun名と、両Agent/評価コードのSHA-256を照合。
API metadataのlastRunTimeは古い値のため鮮度判定に使用していない。
原本は `recovered/h4_20260914T184301Z_60bdcb/`。`recovery.json` に取得ファイルのSHA-256を記録。

| 条件 | 平均スコア | SE | 勝 | 敗 | 分 | エラー |
|---|---:|---:|---:|---:|---:|---:|
| A 現行 | 0.4645 | 0.0144 | 64 | 89 | 47 | 0 |
| B H4 | 0.5996 | 0.0149 | 144 | 48 | 8 | 0 |

各200戦、Red/Blue各100戦。生のmatchesからスコアと件数を再計算してcomparison.jsonと一致。
差B−A=+0.135055、差のSE=0.020761（6.505 SE）、近似95%区間[+0.0944,+0.1757]。
RedはA 0.4713→B 0.5967、BlueはA 0.4577→B 0.6024で、両陣営で改善。
PENALTY終了は双方5件（Aは4敗1勝、Bは3敗2勝）。これは対戦結果であり実行エラーではない。
勝率32%→72%、引分率23.5%→4%。初回として明確な改善だが、まだ現行へ採用しない。

次は事前計画どおり、方策を変えない独立確認実験を各200戦。
実行順のみB→Aに反転。確認用Notebookは `kaggle_nb/notebooks/h4_confirmation.ipynb`。
