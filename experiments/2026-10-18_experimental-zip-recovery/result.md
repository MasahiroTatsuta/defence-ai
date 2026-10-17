# A/B提出ZIPの全回収・最終照合

実験候補A25/B26の実ZIPをKaggle CPU/Private/InternetOffで各7戦、計14戦すべて完走・検査合格、対戦エラー0。全API出力264＋API記録20＝284原票、38,785,265 bytesを回収し、各Notebookでnative原票検査→回収器の全ファイルSHA/API/実4セル照合→別stdlib監査を実施。最後のGETで279/280/281/282各v1のcomplete/実コード/CPU/offline/image/Input/IDを再照合した。実行と全回収は同じセッションで継続した。

| 実験候補 | ZIP | bytes | 検査 | 初回factory込み最大秒 | RSS最大GiB |
| --- | --- | --- | --- | --- | --- |
| A25 | learnera25_20261017_experimental.zip | 4,539,168 | 7/7、エラー0 | 0.633614502 | 0.852905273 |
| B26 | learnerb26_20261017_experimental.zip | 4,539,168 | 7/7、エラー0 | 0.769631681 | 0.847965240 |

各7戦はH4/元提出C0 L50/BenchMarkそれぞれ赤青6戦＋当該ZIP同型1戦、T1最終ZIP用seed26101890。NN計18,973回/cold20回、各315 finite CPU tensors/active37 logits/hidden512、実ZIP展開package由来/必須4関数実呼出し/reset/StaticMaskScope復元を確認。行動空間と有限JSONは未変更の提出CpuPolicy自身でも検査する。coldモデルを事前にstepせず、公式fight.wrap_get_action_from_obsの全体と観測処理を計時し、初回factory費用もチームごとに一度加えた。3秒/7.5GiB/CPU4/指定Py3.10・Torch2.7.0等/新配布9wheel/header照合を維持。resetと次env.stepは別区間なので、公式応答へ重ねて加算しない。

両ZIPはsubmissions/とDesktopに同一bytesで存在する。flat13ファイル/CRC/AST/JSON/64,000,000bytes以下・内部全SHAを最終再確認。元C0 ZIPのmodel.pthと対応checkpoint.jsonだけが異なり、他11ファイルは同一。重みはCPU比較前に固定されたA25/B26（GPU本学習の期限前最後のatomic checkpoint）で、今回の得点から選び直していない。

- A ZIP SHA: 832a92b4010239c1b0dd1804a83bfc64164627398f570e88849648f45c9132c3
- B ZIP SHA: ae2c118d2cd58852445853df737217a38dcee0a0f56d572827e4641119b32e21

両ZIPともsubmission_zip_offline_verified、性能未確定・未提出。探索270/独立追試660は未実施で、7戦を性能標本へ加算せず、優劣・改善は認定しない。投稿サーバーでの受理・未知相手での性能は未確認。既存H4/L50の2選択は保持。入賞検収の再現用source/設定/学習条件/証明書は元GPU実験とCPU bindingへ結び付いている。

旧278は同じA ZIPの1戦が完走した後、検査用manifestをcompact JSONへ再保存したことで元byteSHA照合が失敗した。全55raw/9,461,593bytes/失敗/POSTlockを保持し、本14戦へ流用していない。修正前f8d3808c、実装86811e75、起動固定cb9a15ba、元manifestのbyteコピーだけに修正し、実失敗原票を用いた軽量9群で旧失敗再現→修正後の全checker合格を確認。同じZIP/seed/制限で最初1戦から再実行した。

Macではstdlib/AST/stubとZIP/PTHのbytes・SHAだけを扱い、ML/native/モデルloadは実行していない。新出力はCPU2GiB・全体5GiB以内、空き10GiB以上を維持。

計時診断276/未着手3戦277も全回収・独立監査に合格し、全作業が完了した。今回起動した7保存版は6 complete/旧278 errorで全てterminal、全560原票/84,029,920 bytesを保持し、最新GETで実4セル/ID/CPU/offline/Inputも確認。元CPU18戦は18完走/15合格で、旧274の4.389秒不通過1組は保持する。ZIP14戦を旧18戦へ流用しない。全監視/ログ追跡/caffeinate終了、実行中/回収待ち0。Mac常時稼働は不要。全体正本はoverall_completion.json、ZIPだけのcompletion.jsonは最終ZIP照合時点の履歴として保存。

[全体数値・SHA・最新API照合](completion.json) / [14カード原票集計](matches.csv) / [各Notebookの全回収・監査](../2026-10-18_experimental-zips-retry1/result.md) / [計時診断](../2026-10-17_cpu-timing-resume/timing_analysis.json)。

[計時・残3戦を含む全体完了](overall_completion.json) / [7保存版の最終GET](final_live_recheck.json)。
