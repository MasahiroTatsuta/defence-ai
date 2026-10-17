# A/B実験候補ZIPの実物offline検査完了

279/280/281/282各v1を同セッションで監視→全API出力回収→独立stdlib監査し、各ZIP7戦・計14戦に合格、対戦エラー0。H4/固定C0 L50/BenchMark赤青6＋当該ZIP同型1、seed26101890、warmupなし、3秒/7.5GiBを維持。固定CPU image・Private・InternetOff・Input226/270v1＋配布Datasetv1・実4セルをGET照合。全315 finite CPU tensor、active37 logits/hidden512、実展開Policy出所/必須4関数/reset/cold/StaticMaskScope復元/全13内部SHA/実ZIP本体SHAを検査。

| ZIP | 完走/合格 | 公式境界＋観測最大秒 | 初回factory込み最大秒 | RSS最大GiB | NN回数 | cold回数 |
| --- | --- | --- | --- | --- | --- | --- |
| A25 | 7/7 | 0.580818345 | 0.633614502 | 0.852905273 | 9994 | 10 |
| B26 | 7/7 | 0.734438050 | 0.769631681 | 0.847965240 | 8979 | 10 |

A: submissions/learnera25_20261017_experimental.zip / 4,539,168 bytes / SHA832a92b4010239c1b0dd1804a83bfc64164627398f570e88849648f45c9132c3。
B: submissions/learnerb26_20261017_experimental.zip / 4,539,168 bytes / SHAae2c118d2cd58852445853df737217a38dcee0a0f56d572827e4641119b32e21。
双方Desktop同一bytes、元C0のmodel.pthと対応checkpoint.jsonだけを交換、他11ファイル同一。生成時のpackages.jsonはpendingの履歴として固定し、現在の完了根拠は各jobのrecovery_report.json/audit.jsonとwatch_state.jsonを優先する。

旧278はA/H4赤1戦完走後、準備セルのmanifest compact再保存と元byteSHAの不一致で最終検査停止。全55raw/9,461,593 bytes・POSTlock・失敗を旧dirで保持し、ここへ流用しない。事前記録f8d3808cに従い別retry1の当該1文を元manifestのshutil.copy2へ修正。実失敗原票一時コピーの回帰を含む軽量9群合格。ZIP/13SHA/PTH/seed/14カード/制限/環境/独立checkerは同一。

これらは性能未確定の実験用提出候補。270探索/660独立追試は未実施、優劣・改善は認定せず、性能加算0/未投稿/投稿サーバー実検証なし/既存H4・L50の2選択保持。旧274の時間検査不通過は保持する。計時・未着手3戦は別系統であり、このZIP14戦を旧18戦の合格へ流用しない。全体集約・最後のAPI再確認は2026-10-18_experimental-zip-recovery/completion.json（作成後）を参照。
