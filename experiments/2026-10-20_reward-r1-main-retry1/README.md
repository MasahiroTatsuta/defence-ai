# R0/R1本学習の起動参照修正・同条件再実行

旧292はセル1のprior_input importで停止。全118原本/5,929,706 bytesを回収し、外側/内側/107準備ソースのSHAと保存実コード/metadataを独立照合した。旧原本・POST lockは元dirへ保持し、学習開始/完走/更新はいずれも0。

修正はNotebookセル1で展開ルートOUTをsys.pathへ追加する1行と、実行名/Notebook名のみ。学習式/初期重み/seed/各3h/保存1000更新・epoch3/同T4/8h予算の条件を維持する。verify_local.pyへ -I の別Pythonプロセスで旧参照エラーを再現し、修正版が実prior_input.pyで291の全Inputを検査する回帰を追加した。

live予算は旧292の起動失敗約24秒も控除し26288秒。check_live→build→verify_local→commit→launch preflight→execution commit→push一度→watchで終端・全回収まで実施する。同じjob01に再POSTしない。最新はresult.md/watch_state.json/live/state.json/job01回収票。
