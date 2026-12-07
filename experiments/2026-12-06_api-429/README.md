# Kaggle 一覧API の 429（Too Many Requests）と対策（2026-12-06 08時台 JST）

新しい対戦0。凍結したコード・seed・カード・判定式・再試行の枠・3秒/7.5GiB は変えていない。失敗した呼び出しによるPOSTは0。

## 何が起きたか

- 08:17 JST、E2L探索の controller が POST 前の空き枠の確認（自分の kernel の一覧）で `HTTPError` を受けて止まった（12/05 15:35・12/06 05:22 に続き3回目）。
  E2 の `launch.py` は一覧の失敗のやり直しを持たないので1回で止まる。起動済みの job はすべて回収・検査済みで、止まった時点の未起動は3job。
- 同じ手順（記録を残して `python3 -B control.py`）で 08:18・08:18・08:24 に再開したが、3回とも最初の一覧で同じエラーになって止まった。
- 同じ時刻に EVF・RC の controller も一覧の失敗を受けていた（どちらもやり直しを持つ。連続の失敗が 08:20 に7回）。
- 08:20 に一覧を1回だけ取り直すと、12ページのうち5ページが **429 Too Many Requests** だった。

## 原因

- controller は未起動の job があるあいだ30秒ごとに一覧を取る。自分の kernel は約1,200件で、1回の一覧が12ページ（12回の呼び出し）になる。
- 08:00 に RC の controller を起動し、一覧を取る controller が3つ（E2・EVF・RC）になった。各実行dirの間隔の制限（1.2秒）は実行dirごとなので、合わせると毎秒1回を超える。
  これに各 job の状態の確認が加わる。429 は RC の起動の17分後に始まった。

## 対策

1. **RC の controller を止めた**（08:21、SIGTERM）。RC は 08:00 の起動からPOSTが0件（attempt 0）なので、回収するものは無い。
   RC は E2・EVF・PD に未起動の job がある間は空き枠4以上が要るので、どのみちすぐには起動しない。
2. **一覧の写しの圧縮**（`tools/compact_prepost.py`）。一覧を取るたびに、その写し（約0.9MB）が `live/prepost/` に残っていた。
   一覧を取る controller 1つで1時間に約108MB増え、起動前の空き容量の確認（12GiB）を数時間で下回る見込みだった。
   - 15分より前の写し1,125回分（1.03GB）を、8つの tar.xz（合わせて0.61MB）にまとめた。
   - archive を読み直して、全ファイルが同じ名前・bytes数・SHA-256で入っていることを確かめてから、元を消した。
   - 空きは 12.50GiB から 13.47GiB になった。台帳は [prepost_archives.json](prepost_archives.json)、archive は各実行dirの `live/prepost_archive/`（Git対象外）。
3. **見張り `tools/controller_supervisor.py`**（08:34 起動、08:39 に入れ直し。ログは `experiments/2026-12-06_api-429/supervisor.log`）。
   - 一覧の失敗だけで止まった controller（E2・EVF・PD）を、止まってから300秒あけて同じコマンドで再開する。再開の前に `live/incident_<UTC>_listing_error_auto/` へ記録を残す。
     「一覧の失敗だけ」かどうかは、`post_error.json` の呼び出しの並び（POST前・attempt dir を作る前の一覧）、`error.json`、pending と failed_jobs が空であることで確かめる。
     それ以外の理由で止まったときと、1時間に6回を超えたときは、再開せずに1行出して終わる。
   - RC の controller は、E2・EVF がどちらも全 job を起動し終えたら起動する（一覧を取る controller を2つまでにするため）。
   - 30分ごとに一覧の写しを圧縮する（上の 2.）。
   - 08:34 に E2 の controller を再開した（pid 24734）。

## 08:37 の停止（attempt dir を作った後の429）と見張りの追加

- 08:34 に見張りが再開した E2 の controller は、08:37 に空き枠を見つけて `runs/exploration_12_01` を作った（spec・notebook・job.json・job01/slots・slot_policy）。
  その後、POST前の入力の確認（データセットの一覧）で 429 を受けて止まった。
- この dir には、POSTの直前に書く `job01/post_once.lock` も `execution.json`・`request.json` も無く、git に凍結の commit も無い。POSTはしていない。
- そのままでは、再開しても同じ serial 1 の dir を作れずに止まる（`assert not attempt.exists()`）。そこで、この dir を記録
  `live/incident_20261205T233718Z_datasets_listing_error/unposted_attempt_exploration_12_01/` へ移し、08:38 に同じコマンドで再開した。
  POSTしていないので、再試行の枠は使っていない。
- 見張りにもこの場合（1b）を足して、08:39 に入れ直した（ログは `experiments/2026-12-06_api-429/supervisor.log`、Git対象外）。
  再開する前に次を確かめる。どれか1つでも合わなければ再開しない。
  - 止まった場所が POST前の入力の確認（`launch.post` → `listing`・`get`・`input_status`）であること。
  - POSTの印の無い attempt dir がちょうど1つあり、その dir に `post_once.lock`・`execution.json`・`request.json`・`post.json` が無いこと。
  - git に凍結の commit が無いこと。

## 残る危険

- PD の先頭 job が合格すると、PD の controller も一覧を取り始める。E2・EVF とあわせて3つになり、429 がまた出うる。
  E2 は見張りが再開する。EVF・PD は20回続くまでやり直し、それを越えると止まる。止まった後は、実行中の job の回収を終えてから見張りが再開する（その間、その実行dirは新しい job を起動しない）。
- これから作る E2C・LC の controller も一覧を取る。同時に一覧を取る controller が2つ程度になるよう、起動の時期を決める。

## 12/08 呼び出しを減らす部品 slot_gate（E2C・EVFC に組み込み、POSTの前に凍結し直し）

- 12/08 08:50 JST、RC・PD2 の controller がともに一覧の429で20回連続の失敗に達し、回収待ちに入った（直後の1回の取り直しは通った）。同時5枠のうち実行中は PD2 の2jobだけだった。
- [slot_gate.py](slot_gate.py)：手元の数え（5枠が埋まっていれば一覧を取らない）・一覧の120秒共有（POSTがあれば取り直す）・429の共有（Retry-After、最短120秒）。検査 [test_slot_gate.py](test_slot_gate.py)。
- 組み込んだのはまだPOSTしていない E2C・EVFC だけ。RC・PD2 は凍結済みで走っているので変えない（残りの起動は RC 2job・PD2 1job）。
- 運用：見張りを入れ直し、E2C は RC・PD2 を待たずに起動、EVFC は E2C の全job起動の後に起動。
