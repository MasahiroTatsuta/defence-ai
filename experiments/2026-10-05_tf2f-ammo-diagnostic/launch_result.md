# 残弾1値診断の実装・開始記録

2026-10-05 22:47:25 JSTに実版を再確認。最初の捕捉2試合を[defence-ai118 保存版1](https://www.kaggle.com/code/masahirotatsuta/defence-ai118)で開始し、APIはrunning。kernel ID `137184324`。回収済み・独立検査済みの捕捉0/6、再推論0/12。実NNの元再現はまだ確認していない。

変更前`8126bf9`、実装`fb9f628`、再推論の時間/RSS検査も保存した実行版`536fb4f`。ローカルの軽量・スタブ11群が成功した。ASRCAISim1/Ray/torchをMacで起動せず、pickleもロードしていない。この成功は実NN・提出互換性の保証ではない。

入力はdefence-ai4版2、defence-ai11版1、元アンカーのdefence-ai114版1。全てcompleteをGET照合後、新規slug不存在を認証済み全所有一覧で確認しPOST一度。保存4セルSHA・実旧image・CPU/Private/Internet Off/TPU Off/Inputを再照合した。環境復元・全原票SHA・Agent・L50・ZIPのチェックは各Notebookと回収時にも必須にする。制限は3秒・7.5 GiB・1,800秒のまま。

全計画は300秒・243秒・519秒の固定3条件。最初A/TF2F捕捉2試合→独立回収検査→4再推論→成功時に残りA/TF2F捕捉4試合を最大2系統→全原票後に8再推論。合計6捕捉/12forward、予定の最後はdefence-ai122版1。元行動/hidden/RNG/logitsの完全再現と同入力対照を必須にし、介入で行動が変わるかは進行条件にしない。性能標本0・自動採用なし・正式no_candidate_selected/Agent/L50/ZIP維持。

監視PID `62703`、通常idle sleep抑制PID `62704`の生存を確認。`controller_state.json`に実行中job1・未開始job2〜5、失敗記録なし。Macの電源・通信と蓋を開けた状態の継続が必要。監視器は原票の回収・独立検査・次段階開始まで担当し、異常で新規開始停止・別系統は取消せず回収する。POST lockを消したり同じslugへ再送しない。

[開始証拠・ハッシュ](launch_verification.json) / [実装・実行順・診断の限界](README.md) / [5 Notebook固定計画](campaign.json)。この記録は開始時点のsnapshotであり、現在の進捗は`controller_state.json`と各jobの`recovery_report.json`を確認する。
