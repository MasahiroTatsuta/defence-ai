# R0/R1本学習用の実行接続

接続・条件確認後、ユーザーの起動・全回収指示を受けdefence-ai292 v1を起動した。最新は[result.md](result.md)とwatch_state.json。以下は実施した起動手順であり、同じjob01へ再POSTしない。

リポジトリrootで、まずread-only確認・生成・軽量検査・コミットを行う。check_liveはGPU quota/refresh・固定Inputとimage・旧R1実行の終端・ローカル空きを再確認する。予算が変わったら古いNotebookを使わない。

```bash
.venv/bin/python -B experiments/2026-10-20_reward-r1-main/check_live.py
.venv/bin/python -B experiments/2026-10-20_reward-r1-main/build.py
.venv/bin/python -B experiments/2026-10-20_reward-r1-main/verify_local.py
git add -- experiments/2026-10-20_reward-r1-main kaggle_nb/notebooks/reward_r1_main.ipynb
git commit -m 'Freeze R0 R1 main live binding before execution'
.venv/bin/python -B experiments/2026-10-20_reward-r1-main/launch.py preflight
git add -- experiments/2026-10-20_reward-r1-main/job01/execution.json
git commit -m 'Bind R0 R1 main execution'
.venv/bin/python -B experiments/2026-10-20_reward-r1-main/launch.py push
.venv/bin/python -B experiments/2026-10-20_reward-r1-main/watch.py
```

pushはPOST lockを作成して一度だけ送信する。受付不明時にlockを削除して再送しない。保存版番号はpreflightのlive所有一覧から決める。実execution割当後のbuild/check_liveによる書換えは禁止。

watchは30秒GET、保存版SSE、300秒無応答検出、Macスリープ防止を起動し、終端で成功/失敗とも全出力回収を行う。Codexも同じセッションで対応し、無応答時はresponse_watch/retry_request.jsonと原票を残して同条件の新しい実験dir/保存版を作る。旧版は監視・全回収を継続する。旧版がまだ予算を使い得る場合は次の本学習を二重起動せず、その理由と再開先を記録する。全8h予算・各3h・seed・更新数・採否境界を緩めない。

正常な最終票はjob01/recovery_report.jsonとjob01/saved_version_audit.json。原本はjob01/recovered/inventory.jsonに全SHAを保持する。API版数/Private/T4/Internet/image/Input・4セル・全fileを照合してから成功認定する。

ローカルの検査はstdlib/stub/ASTのみ。ローカルtorch/Ray/native/model/pickleロードは禁止。本学習がnativeで完了した証拠はまだない。
