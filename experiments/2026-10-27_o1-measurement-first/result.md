# O1研究の10 GiB承認反映と最初の計測対の準備

ユーザーの「OK」を、直前の10 GiB上限変更の提案への承認として記録した。
対象は次のO1研究1回。既存原本を含む論理保持上限を10 GiBへ変更し、旧実験の5 GiB条件・完了票は維持する。
[承認原票](approval.json)は承認対象の旧予算・工程契約・69 jobテンプレートのSHA/bytesを固定している。

- 全工程の予約は **9,714,641,674 bytes（9.047465 GiB）**。
- 承認上限は **10,737,418,240 bytes（10 GiB）**、余裕は **1,022,776,566 bytes（0.952535 GiB）**。
- 計測8戦、学習後資源30戦、3者性能780戦、最終実ZIP7戦、GPU全試行8時間の工程は従来どおり。
- COWの共有効果と未実測の共通Input削減分を予約から控除していない。

[予算計算](../../kaggle_nb/full_pipeline_budget.py)に明示的な保持上限と対象研究の承認記録を渡す経路を追加した。
既定呼出しは従来の5 GiBのまま。承認欠落・別研究・未承認・上限不一致は5 GiB超への変更を拒否する。
上限変更だけでは`launch_ready`にならず、空き容量・回収用余白の判定も維持する。
[承認反映後の計算](preparation/budget_report.json) / [工程契約](preparation/execution_contract.json)

## 最初の通常／計測1対

固定R0・H4相手・赤側、通常→計測の2ケースを最初にする。
同一seed・同一CPU・別の新規プロセスを要求し、未使用seed監査前なのでseed値はまだ割り当てない。
この2ケースは性能比較へ加算しない。全出力の上限64 MiBは診断全体512 MiBの内数とする。
最初1対を全回収してnative中立性が合格するまで、残り6ケースと学習を開始しない。
[具体的な準備票と未完条件](preparation/first_pair_plan.json)

実学習で使った保存版294のEnvironment/Generator/Worker/学習フック/設定とR0 ZIPをSHAで固定した。
共通ソース110件のZIP/memberを検証し、一時ディレクトリの凍結Environmentへ計測用の別モジュールを配置した。
旧Environmentのbytes、通常env設定が変わらず、計測群の設定差分がenv選択と計測フラグだけであることを確認した。
これはファイル配置と設定の検査であり、実シミュレータ・実Generatorの実行成功ではない。
[配置検査](preparation/overlay_placement_check.json) / [設定preview](preparation/env_overlay_preview.json)

次は実Generator向けのstream記録器、実行Notebook、監視・全回収controllerの接続を完成させる。
その後、共通ソースInputの公開・固定版確認、未使用seedの監査、live CPU枠確認を行って最初1対を実行する。
既存CPU用Fightの記録器だけで学習Environment側の中立性を確認したことにはしない。
GPU残枠確認は後続学習の起動条件として残し、最初のCPU対の代わりにGPU学習を起動しない。

## 検証と再開先

Python 3.10の軽量回帰 **43件合格**。承認の誤適用拒否、上限変更後も全工程・採否・起動条件が維持されることを含む。
準備票と凍結入力のSHAも再検査合格。[検査票](checks.json)
準備処理の初回は旧jobファイルが`jobs`キーを持つ辞書だったため計算前に停止し、読み出しを修正して再実行した。
この停止による原本変更・外部起動はない。

```bash
.venv/bin/python experiments/2026-10-27_o1-measurement-first/prepare.py --verify
```

`prepare.py`の作成処理は既存の準備票へ上書きしない。
旧予算・旧工程契約・旧job原本は承認時のSHAのまま。
新規Kaggle POST・対戦・学習・seed予約・ML/Ray/ASRC起動は0。監視プロセスも起動していない。
R0 ZIPのbytes/重み/採否は変更していない。
