# TF2F初回のエラー回収（2026-10-05）

[defence-ai70](https://www.kaggle.com/code/masahirotatsuta/defence-ai70) 保存版1 / kernel137110637はAPI `error`。117実行成果物＋API6原本、計123件 / 30,084,323 bytesを回収し、全サイズ・SHA・実版・保存4セル・旧image・CPU/Private/offline・Input・環境・元helper・Agent・固定L50・ZIPを独立に照合した。過去のfailed/summary/error1/POST lockは保持。

最初のTF2S基準側1試合はシミュレーションを完走している。対戦ログ・validator・行動時間・RSS・全原票の独立検査に合格。保存TF2アンカーと全行動・観測・物理・乱数・共有弾・結果が一致し、NNに戻す入力変更は0。1,630回のNN出力について元マスク禁止スロットの-inf以外の異常とhidden非有限は0、行動の保守的合計最大0.263154秒、RSS 0.883995 GiB。基準側の結果は診断として保存し、性能標本へ加算しない。

停止原因は対戦後の検査器の `KeyError: 'trace'`。`check_result`が返す行はtraceを含まない。`capture_verify.check_capture`は元の原票検査から得た`checked['trace']`を持つ一方で、入力の`row['trace']`を参照していた。同じ未補完行でエラーを再現し、原票から独立に検査したtraceを補完した行で全追加検査が成功することを確認した。この回収処理は旧実行コードを変更しない。

別の未解決事項もある。保存観測・行動・推論前後RNGは以前と一致するが、基準側の推論前hiddenハッシュと、以前の再推論で得た推論後hiddenハッシュは一致しない。原因や差の大きさは未確認。全物理・行動・RNG一致からhiddenのbytes一致を推定しない。旧pickleをMacで読み込まず、Kaggleで実値・構造・成分差を確認してから段階ゲートを扱う。

監視は10:48:59→10:58:49 JST、9分50.35秒で新規開始停止。PID50062/caffeinate50063終了、実行中0。候補TF2Fは未実行、残り171試合（候補側1＋残り診断10＋新規比較160）未開始。完走基準側1件の回収と、診断対のゲート合格0/6を区別する。旧監視器はゲート検証0/12のまま停止しており、ここで1件をキャンペーン成功へ書き戻さない。

今回POST0、追加学習0、性能比較0/160・not_evaluable・正式no_candidate_selected。TF2Fの動作・性能改善は未確認。

[機械検査結果](verification.json) / [全原本台帳](inventory.json) / [失敗箇所](failure_excerpt.txt) / [次の修正と検証](next_steps.md)。
