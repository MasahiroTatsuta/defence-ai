# TF2：共有弾診断から160比較までの無人監視

ユーザーの「全試合並行・前回同様の監視器で一貫して進める」指示（2026-10-04）に基づく。
変更前状態は830bc74。最終提出Agent・固定L50・提出ZIPは保持する。
追加計測とTF2の単一変更を実験専用helperへ置き、元30 helperはbyte一致のまま。

## 実行範囲

| 段階 | job | 試合 | 次へ進む条件 |
|---|---|---:|---|
| 受信共有弾の読取り診断 | 1〜3 | 12 | 最初の1対後、残り2本を並行。元TF1との全物理・NN・観測・乱数・結果一致、実共有UUIDと鮮度確認 |
| 通常A対TF2の動作診断 | 4〜6 | 12 | 全12読取り診断合格後に最初の1対、検査後に残り2本を並行。保存A再現、targetだけ変更、ゲート・初変更前一致 |
| 未使用20 seedの本比較 | 7〜26 | 160 | 全24診断の回収・原票検査後、8件ずつCPU2系統で順次実行・回収 |

計184試合、26 Notebook。2系統以内の並行で、段階を越えて先行開始しない。
各系統は前回原票の再検査を次回の条件とする。異常・欠損・NaN・制限超過で全新規開始停止、
既に動くもう一方はキャンセルせず、取得できる完了/失敗出力を回収する。
最初の診断に限り1系統で、通過後に2系統となる。

元[設計](../2026-10-04_tf1-postmortem/next_plan.md)ではTF2実装を診断後としたが、
今回はユーザーの無人一貫実行の指示に合わせ、診断の前に後段を待機コードとして実装・検査・コミット保存する。
実際のTF2有効化は全受信診断合格後で、監視中のソース編集・Git自動変更は行わない。
採用や提出物更新も自動では行わない。終了時は比較結果のみを保存する。

## 計測と単一変更

受信Actorが既存makeObsで構築した`ourObservables/msls`の生存・発射済み弾とtarget UUIDを別側録へ保存する。
別ID正規化器は元ID表のcopyを読むだけで、元NN/観測/配列/乱数/射撃履歴を変更しない。
TF2は元TF1の距離阻害triggerと全発射ゲートを保ち、自機弾の同標的除外を共有味方弾へ広げる。
最小raw RNorm/indexの選択、候補なしなら元NN行動、target=0、MWS、操縦、承認待ち、重みを維持する。

送信時刻は共有公開JSONに残らないため、それを計測済みとはしない。
受信キャッシュ内のミサイル`motion.time`（TT）と現在時刻の差を実測し、生存発射済み弾で0〜1秒のみ許容する。
不明時刻・無効/0 UUID・自機弾欠落・cached msls不一致はエラー。
生存射手に限定せず、死亡した味方の飛翔弾が実際に含まれる診断も段階通過に要求する。
物理真値との集合差を事後に記録するが、真値はActorの判定入力へ渡さない。

元のTF1計測形式を検査に再利用するため、TF2の物理/NN/ゲート側録内部は`TF1`instrumentation variantを保持する。
実際の比較variantは実行カードと`shared_manifest.mode=TF2`で必ず区別し、旧TF1の性能へ加算しない。
回収検査は受信UUIDの除外集合でTF2を独立に再計算する。raw UUIDと同試合のtrack_idsの対応も検査する。

## 固定環境と統計

CPU/Private/Internet Off/TPU Off、元Input defence-ai4版2とdefence-ai11版1。
旧image `gcr.io/kaggle-images/python@sha256:dafd4ce5668bbf1ad422e4c109e0f18c9623c3a7c7f48b0235f13142755c40b9`固定。
Python3.10・指定ライブラリのfingerprintを元診断と照合。行動3秒、RSS7.5GiB、試合外側1800秒、Notebook6時間、復元45分。
固定L50 SHA `0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d`。

本比較はseed26100410〜29、赤青、H4/BenchMark、A/TF2の160件。
主指標は陣営平均した20 seedのH4対応差/SE。正の2 SE以上（SE>0）、相手/陣営で負の2 SE悪化なし、
全160原票/エラー0のみ独立追試候補とする。診断24件と旧TF1は加算せず、途中の得点で終了・seedを変えない。
正式採用は別seedの独立追試後。最終提出条件検査・GPU NaNの残作業は保持する。

## 起動・状態・停止

ローカル標準ライブラリだけの監視器。ASRC/Ray/torchをこのMacで起動しない。
APIはfetch_kernel.pyのBearer/GET経路、POSTは新規slugへ一度だけlock付き。
応答不明時に再POSTせず、保存版・内容・全原票SHAを照合してから利用する。

```bash
.venv/bin/python experiments/2026-10-04_tf2-unattended/controller.py --watch
.venv/bin/python experiments/2026-10-04_tf2-unattended/controller.py --status
.venv/bin/python experiments/2026-10-04_tf2-unattended/controller.py --stop-new
```

監視中は排他lockで二重起動を拒否。ログ/進捗/回収/集計はこのディレクトリへ保存し、Gitに自動追加しない。
通常idle sleepは監視PIDに結びつけたcaffeinateで抑制し、終了時に解除する。
Macの電源・ネットワーク・蓋を開けた状態が必要。手動sleep/蓋閉じ/停止では開始済みKaggleだけが継続し、
未開始jobの自動起動・回収は監視器再開待ちとなる。

最初の実行先は[defence-ai38](https://www.kaggle.com/code/masahirotatsuta/defence-ai38)。
後続のslug/順序/原票アンカーは[campaign.json](campaign.json)、[Notebook仕様](execution.json)に固定。
[軽量検査](verification.json)は実Kaggle完走の証明と区別する。
本比較は前回実測8時間33分に診断24件を加えるため、所要時間は未測定（全体10〜14時間程度の暫定見込み）。
