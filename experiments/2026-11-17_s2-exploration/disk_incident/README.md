# 2026-11-17 空き容量不足で新規job起動が停止（S2探索720）

## 経過（UTC）
- 12:35:46 controllerが exploration_12 の起動前チェック `launch.py:18`（`shutil.disk_usage(HERE).free>=12GiB`）で停止。空き8.68GiB。`live/post_error.json`（AssertionError）。
  controllerは `draining_review_required` に入り、POST済みjobの回収・検査だけ続行（新規POSTなし）。実験の条件・seed・判定は不変。
- 記録の大きさは1jobあたり約25MB（runs/ 合計 < 250MB）で、容量減の主因ではない。
- 12:4x 再生成できるキャッシュを削除（ユーザー承認）：`brew cleanup -s --prune=all`（約1.6GB）、`uv cache clean`（1.1GiB）。空き8.62→10.38GiB。
- 13:1x 未使用の古い Codex 本体 `~/.codex/packages/app-server-daemon/releases/0.168.0-x86_64-apple-darwin`（441MB、稼働プロセスなし、current は 0.169.0）を削除。空き11.82GiB。
  Codex の会話履歴（`~/.codex/sessions`）は削除していない。
- 13:21 exploration_0〜10 の11jobが受理済み、実行中は exploration_11（defence-ai770）だけ。

## macOS アップデート準備スナップショット（削除前の記録）
原出力：[snapshots_20261117.txt](snapshots_20261117.txt)、[softwareupdate_list_20261117.txt](softwareupdate_list_20261117.txt)。

| 名前 | UUID | XID | Purgeable | 所在 |
|---|---|---|---|---|
| com.apple.os.update-2C083E7D042E96779F886D9092C61E88A0E7AB9EE4C8ACE14FD9C26E43B17C55 | 1D5F6F18-94CA-49DA-BA2D-938D5C162042 | 29947272 | No | System volume（disk1s2s1）＝現在起動中のOSの封印スナップショット |
| com.apple.os.update-MSUPrepareUpdate | 11219C2A-5F7F-4BAA-9063-5F9B818FE08B | 31097427 | No（"This snapshot limits the minimum size of APFS Container disk1"） | System volume（disk1s2s1） |

- Data volume（disk1s1）のスナップショットは0件。Time Machineのローカルスナップショットではない。
- 現行 macOS 15.7.9（24G830）。待機中の更新：macOS Sequoia 15.8.3（24H241、1,114,249KiB、要再起動）、Safari 27.2（238,722KiB）。
- コンテナ disk1：割当可能121.0GB、使用108.3GB、未割当12.7GB。System 14.6GB / Data 84.0GB / Preboot 4.9GB / Recovery 1.3GB / VM 3.2GB。

### 手で削除しない理由
- どちらも封印された System volume 上のOS更新スナップショットで、Purgeable=No。`tmutil deletelocalsnapshots` の対象外で、起動中のOSから消すには sudo/SIP の操作が要り、起動不能や更新準備の破損の危険がある。
- MSUPrepareUpdate は 15.8.3 の更新準備そのもの。アップデートを適用すると、更新処理がこれを使って片付ける。先に消すと準備のやり直し（再ダウンロード・再作成）になり、かえって容量を使う。
- よって「記録した上で、アップデートの適用で解消する」。適用後に一覧を取り直し、解消を確認して追記する。

## 再開の手順（実行中jobを再起動で切らない）
1. exploration_11 の回収・検査が終わると、draining中のcontrollerは `live/error.json` を書いて終了する（実行中jobは0になる）。
2. その後にユーザーが macOS アップデートを適用（再起動）。実行中jobがない状態で再起動するので、監視の途切れによる誤った「300秒無応答」上げ直しは起きない。
3. 再起動後、`live/post_error.json` / `live/error.json` / `live/state.json` を日時付きの名前へ退避し、空き≥12GiBを確認して `python3 -B control.py`（独立セッション）で再開。残り exploration_12〜19 を最大5並列。

## アップデート適用後の確認と再開（2026-11-17 14:38 UTC）
- macOS 15.8.3（24H241）へ更新済み。System volumeのスナップショットは新OSの封印1件だけになり、MSUPrepareUpdateは解消（[snapshots_after_update_20261117.txt](snapshots_after_update_20261117.txt)）。空き21GiB（≥12GiB）。
- drain完了時点で exploration_0〜11 の12jobすべて `all_raw_independently_verified`、実行中0、retry使用0。
- `live/error.json` / `post_error.json` / `state.json` を `*_20261117T1438_*` へ退避し、`python3 -B control.py` で再開（残り exploration_12〜19、最大5並列）。条件・seed・判定は不変、期限 11/20 14:59 UTC。
