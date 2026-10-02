# 計測結果の回収確認（2026-10-02 12:27 JST）

ユーザーの「回収してください」に対応し、作成候補 `masahirotatsuta/defence-ai-shadow-gates-20261002` を既存fetch_kernel.pyのBearer方式でAPI照会した。

**DNSエラー（URLError / Errno 8）により、回収はできていない。ダウンロード0件、POST未送信。** 保存した[照会原本](recovery_checks/20261002T032747Z_report.json)には日時・対象・例外を記録した。HTTP到達前に失敗したため、Notebookの存在/保存版/現在の実行状態/出力の有無は未確認。

前回の[API開始確認](API_RESULT.md)でもPOSTは未送信だった。こちらから9試合を開始した記録はなく、経過時間だけで実行済み/完了とは扱わない。旧B42/L50出力を今回の計測結果へ置き換えて回収しない。

Downloadsにもshadow/defence-ai/kaggle名のファイルは見つからなかった。別名で手動実行された可能性までは否定しない。別Notebookで実行済みの場合はそのNotebook名/URLを回収先として特定する必要がある。

次はAPI通信が可能なセッションで存在・保存セル・計画IDを照会し、該当計測が実行済みなら出力を回収してshadow_verify.pyで固定manifestと検査する。存在しない場合は、認可済みの新規計測のAPI開始を進める。追加の実行承認は不要。通信制限の解除自体はこのセッションから操作できない。

計測の成績・代替射撃機会は未測定、固定L50/提出ZIPを維持する。

## 回収先の確定（2026-10-02 12:30 JST）

ユーザーから `defence-ai13` と編集URLを受領した。以後の回収先は **masahirotatsuta/defence-ai13** とし、仮のdefence-ai-shadow-gates-20261002を照会対象にしない。新規作成や再実行は行わず、既存defence-ai13の保存版と出力の回収を優先する。

指定先へのAPI pullも同じDNSエラーで失敗した。[API照会原本](recovery_checks/20261002T033011Z_defence-ai13_report.json) と [固定した回収先](recovery_checks/target.json) を保存。Web閲覧ツールでも編集URLは取得できなかった。保存版・実行状況・完走試合数・出力の内容は未確認、回収0件。前回こちらが未開始だったことを理由に、ユーザーが指定したdefence-ai13まで未実行と断定しない。

ネットワーク接続可能なセッションで、この指定先からfetch_kernel.pyで原本を取得し、保存4セルのSHA/CPU/入力/実行版/plan_idを照合後、shadow_verify.pyをローカルの信頼済みmanifest.jsonで実行する。Notebook名/URLの再質問は不要。

## Internet ON後の再試行（2026-10-02 12:33 JST）

ユーザーからKaggle NotebookのInternetをONにした旨を受領し、defence-ai13のAPI回収を再試行。こちらの作業環境からKaggleの名前解決が再びErrno 8で失敗。[再試行原本](recovery_checks/20261002T033334Z_internet_on_retry.json)。ダウンロード0件、保存版/状態/結果/保存版Internet設定は未確認。Notebook側の設定変更をAPI接続成功とは扱わない。

API通信が使える作業環境で回収を再開する。現在の環境を使う代替は、ユーザーがdefence-ai13の完了した保存版OutputをZIPでDownloadsに保存し、こちらがそのZIPを取り込んで原票/版/4セル/計画/SHAを検査すること。これらは未実施。回収だけのためにNotebookを再実行しない。

## Output ZIP受領後

Downloadsから回収し、全9試合の出力/ログ検査は成功。[回収結果と削除状況](RECOVERED_RESULT.md)。元ZIP削除は権限エラーで未完了。上記の未回収状態は受領前の履歴。
