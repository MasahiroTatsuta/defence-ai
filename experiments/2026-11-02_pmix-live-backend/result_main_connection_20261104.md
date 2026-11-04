# 検証済み4群から本学習への接続

ユーザー「検証済み4群から本学習への接続・実行」により、全4群の独立合格票・精算票・本学習Input票を固定し、Source497からCtrain/Pmixのmain実行へ接続した。旧原本・旧GPU消費・22h/16GiB上限は継承する。

| 役割 | 保存版 | kernel ID | Notebookの実処理開始（UTC） |
|---|---|---:|---|
| Ctrain | 502v1 | 142703429 | 2026-11-04 12:50:32.972514 |
| Pmix | 503v1 | 142703438 | 2026-11-04 12:50:27.146690 |

POST応答・保存版1・実SSEのOUT行を確認し、現在の保存版設定からGPU/private/指定image/Inputを照合した。本学習時間は各10800秒、同時2件、同T4・別UUIDの比較。固定seed27812000・fresh R0初期重み・両群通常教師/係数1・worker2を維持する。Source ZIP内の実configをローカルの純粋関数で検査した（ローカルでML/Ray/nativeは起動しない）。

Inputは497/270/401と、独立検査済み498/499/500/501の計7件。本学習Notebook内でも全4群のnative票・Source票SHAを照合する。POST直前にAPIからC0/B26/初期ZIPと、先行4群のnative票・Source票を再取得してSHAを検査した。実Notebookはtemplateから正式releaseへ束縛し、全7根拠・提出セル・spec・requestのSHAを固定した。

両群の全lease25760秒を最初のPOST前に永続予約し、将来検査1800秒を保持した。直前の予算上界は69278.046秒/79200秒。初回POST受付不明なら2件目は送らず、予約と原本を保持して回収する。完全main再試行は予約していないため、自動再POSTは拒否し、既に起動した全版の監視・回収を継続する。

`main_supervisor.py` は、30秒監視/SSE/300秒無応答検出→全出力回収→`run_main_gate.py` による独立検査→全原票とquotaの精算→`main_completion.json` を接続する。先行精算票を上書きせず、main精算票とquota snapshotを別に保存する。旧CPU494/495は別監視で未解決のまま保持し、回収済みとは扱わない。

起動後、照会中に到着した新着progress時刻が照会開始時刻より後になることを監視側がValueErrorにしていた問題を修正した。新着応答として扱う回帰検査に合格し、GPU実行を停止・再POSTせず監視だけ再開した。原本のSHA検査を同じ一覧の各行ごとに繰り返す負荷も、一覧snapshotごと1回へ削減した。

軽量検査はmain Notebook束縛/7 Input、実4群の保存票を使う模擬転送、改変・重複拒否、2群全時間の永続予約、受付不明時の2件目抑止、全回収→gate→精算の順序、quota遅延待ち/前段保持、GPU台帳34件等が合格。実mainの3h完走・学習更新・最終CPU再読込み・全回収・main独立gateは、実行終了後に確認する。起動受理や環境構築をmain合格・性能改善・採用へ加算しない。

再開先:

- `main_watch.pid` / `main_supervisor.log`：新main監視。
- `main_launch_receipt.json`：実POSTと現在設定の照合票。
- `main_release.json` / `main_pair_plan.json` / `main_pair_reservation.json`：正式固定票と両群予約。
- `runs/main_defence-ai502/`、`runs/main_defence-ai503/`：原本・SSE・終了後の全回収先。
- `main_failure.json`：判断・修正が必要な新エラー時。
- `main_completion.json`：全回収・独立検査・精算完了時。
