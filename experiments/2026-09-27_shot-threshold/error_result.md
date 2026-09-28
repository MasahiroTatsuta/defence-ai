# 保存版7のエラー回収と診断修正（2026-09-27）

**2026-09-28更新**: 保存版8の16戦を回収・エラー0。今回の射撃上限固定Dは採用しない。[最新回収結果](complete_result.md)。以下の再実行案内は回収前の履歴。

**現行Aの3戦は完走・旧ログ一致。4戦目の初回行動が3秒制限に達し、候補Dへ進む前に停止した。射撃変更の効果は未検証。**
全体12分51.805秒、完走3/16・エラー試合1、候補0戦。性能成績として採用・合算しない。

[原本と照合結果](recovered/shot_threshold_20260927T120743Z_eebf91/recovery_analysis.json) /
[原本SHA台帳](recovered/shot_threshold_20260927T120743Z_eebf91/recovery.json) /
[失敗した試合のログ](recovered/shot_threshold_20260927T120743Z_eebf91/matches/A_26092604_Blue_1/match.log)。

## 原因として確認できた範囲

A_26092604_Blue_1のBlue初回チーム行動が3.000495071秒でタイムアウト。
環境stepは0、診断側へ戻ったPolicy呼出しも0。最初のPolicyの処理中に中断した。
RSSは939,098,112 bytes（約0.875 GiB）、4CPU・Internet Off。メモリ上限7.5 GiBによる停止ではない。
完走した3戦の初回行動は2.020579、1.857582、1.965323秒だった。

src/fight.pyのstep_fowardはTimeoutErrorを捕捉すると行動空間から代替行動を抽選する。
今回、その代替行動に対応するPolicy判断記録がなく、begin_deployでKeyErrorが続発していた。
時刻0の初期状態・設定・開始乱数は、同じBlue条件の完走反復と一致。
モデル構築・重みロード・初回推論を含む最初の処理のどこが遅れたか、ホスト側負荷が寄与したかは、現ログから確定できない。
しきい値候補のバグや性能悪化と結論しない。

## 回収の照合

fetch_kernel.pyでdefence-ai5保存版7を回収。実Notebookは実行前コミット57dafd6のコードASTに一致。
全helper・配布ソース・Agent/H4・重み・環境manifest/freezeを照合。CPU/Internet Off、Inputはdefence-ai4を確認。
3完走は得点・制限・射撃指令/実発射/残弾を検査し、保存版6の物理/観測ログの展開bytesと一致した。
原本summary/analysisはfailed/pendingのまま保管し、recovery_analysis.jsonへ独立した回収結果を保存。
出力109件（bytecode除外）のうち重複ZIP以外108件と、実Notebook/metadata/log4件の計112原本SHAを保存。
重複ZIPは実行時SHA・全展開内容を固定提出ZIPに照合し参照する。署名付きURLは/tmpだけ。

## 修正と検証

[修正版Notebook](../../kaggle_nb/notebooks/shot_threshold_diagnostics.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/shot_threshold_diagnostics_cells.md)はdiagnostic_revision=2。
実行前状態は57dafd6へ保存済み。

- action_timing.pyで元のTimeoutErrorのtraceback・チーム・呼出番号・制限値を記録。
  RuntimeErrorとして既存の無効試合処理へ渡し、代替乱数行動へ進ませない。
- compare_validate.pyは行動例外を検出した試合のログをcompleted=falseで閉じ、metrics.jsonへ実時間・CPU時間・元の例外を保存。
  評価器が例外を捕捉して戻っても、wrapperは不完了として終了する。途中summaryと完走済みログは保持する。
- check_outputs.pyでも行動例外のある試合を拒否。時間超過を有効試合へ変換しない。

verify_timeout.pyで元のstep_fowardから代替行動が出る経路を再現し、修正版では抽選0回・元の例外保存・wrapper終了時の不完了保存を確認。
通常の行動は同じオブジェクトを返し乱数不変、通常例外も保持。実torch/Ray/ASRCは起動しない。
verify_local.pyで実deploy軽量9分岐×A/D、実4条件ログ、4セル16戦fixtureと6失敗経路も再検証。

**修正したのは失敗処理と診断情報。初回行動の遅延解消や、実Kaggleでの再完走は未確認。**
3秒/7.5 GiB/最大4CPU、初回ロードを含む計測、モデル/ZIP/戦術は維持。自動再試行・制限緩和・計測前のモデル予熱はしない。

## 次回実行

既存defence-ai5へ修正版をインポートし、CPU・Internet Off、Inputはdefence-ai4保存版2 Outputだけで新しいSave & Run All。
途中セルの再開や旧保存版7の再実行はしない。A8戦を改めて照合後D8戦、約60〜90分目安・全体3時間。
タイムアウトが再発したら不完了として回収し、保存された元のtracebackとCPU時間から遅い処理を特定する。
既知TensorFlow依存不整合2件・公式未提出は継続。環境準備Notebookの再実行は不要。
