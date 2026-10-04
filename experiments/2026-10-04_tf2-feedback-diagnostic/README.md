# TF2の前回射撃入力を切り分ける診断

2026-10-04。変更前保存`dbaf901`、[前回固定した診断仕様](../2026-10-04_tf2-postmortem/next_plan.md)を実装。最初の1対→残り10試合をCPU最大2系統→全12原票のローカル再検査後に別Notebookで再推論する。性能標本追加0、TF2不採用/no_candidate_selectedを維持する。

## 固定する実行

| job | Notebook | 内容 | 開始条件 |
|---:|---|---|---|
| 1 | defence-ai64版1 | 26100410/Blue/BenchMark、元TF2/側録付き、計2試合 | 実装・軽量検査・Git保存・Input/slug不存在GET確認 |
| 2 | defence-ai65版1 | 26100423/Red/H4、26100425/Red/BenchMark、計4試合 | job1の原票・保存TF2再現成功 |
| 3 | defence-ai66版1 | 26100412/Blue/BenchMark、26100418/Red/H4、26100414/Blue/H4、計6試合 | job1の原票・保存TF2再現成功 |
| 4 | defence-ai67版1 | 5変更機＋対照4機＝9スナップショットの1判断再推論 | job1〜3全12件の独立回収検査成功 |

元30 helperと共有TF2の4 helperはSHAを維持。追加計測は別helperで、実評価Agent・固定L50・提出ZIPは変更しない。
既存の受理指令・physics・NN・RNG・共有観測・結果を側録なし/ありで全比較し、回収後は該当する保存TF2原票とも一致させる。過去のTF1アンカーを今回のTF2アンカーに代用せず、今回6条件の実TF2原票を`execution.json`へ固定した。
UUIDの字面はプロセス間で変わるため、元検査器の参照構造比較と同ゲームUUID/真値対応の検査を使う。その他の原フィールドの除外は既定の`adapter_seconds`/`measurement_seconds`だけ。

初変更の次判断の全実観測/実hidden/推論前後のPython・NumPy・torch RNG/実NN行動/空間・step引数を保持する。コピーはRNG/元観測を変えないことをその場で検査。pickleの書き出しは行動時間の計測外、コピー処理は元Policy全体時間に含まれる。共通の3秒/7.5GiB/1800秒を維持する。
pickleは自分のPrivate出力だけを元manifestとSHA照合後にKaggleでロードする。Macではロード/torch/Ray/ASRC起動をしない。

再推論は初期化による乱数消費を捨て、同じ実観測/hidden/RNGへ復元してから行う。元NN行動だけでなく実hidden遷移/推論後RNGの完全再現を必須とし、同入力をもう一度計算する陰性対照も一致させる。変更するのは親観測の射撃6値だけ。変更0例の4機は同入力対照のみで、介入はしない。
モデルが返す有限logits/hidden、sampleされた行動を保存する。変化0も記録し、長期得点や方策改善へ変換しない。

旧image固定、CPU/Private/Internet Off/TPU Off、最初3 NotebookのInputはdefence-ai4版2＋defence-ai11版1。再推論だけこれらに診断64/65/66版1のOutputを追加する。追加Outputの内容を回収済みスナップショットSHAと照合する。依存版は元Kaggle環境記録との一致を必須にする。

## 操作と現在地

`python3 experiments/2026-10-04_tf2-feedback-diagnostic/build.py`で4 Notebookと固定計画を生成、`verify_local.py`でスタブ9群を検査済み。ローカル確認は元行動/hidden/観測/RNGの保存、欠損・改変拒否、段階ゲートと全Notebook構文/SHAの検査であり、実NNや評価環境の保証ではない。
実装・Notebook・検証報告をコミット後、`controller.py --watch`が開始・回収・独立再検査・次段階進行を行う。`--status`で状態、`--stop-new`で以後の新規開始だけ停止。POSTは各Notebook一度、排他lock/応答不明時再送禁止。異常で新規開始を止め、別系統の実行は取り消さず回収する。Git/Agent/ZIPを監視器が変更することはない。
Mac電源/通信・蓋を開けた状態が必要。監視中の通常idle sleepだけを抑制し、完了/停止で終了する。

このREADMEは実装保存時点の説明。最新の開始・回収状況は`launch_result.md`と`controller_state.json`を参照する。
