# TF1の16試合診断開始（2026-10-02）

2026-10-02 15:35:40 JST、APIから [defence-ai14](https://www.kaggle.com/code/masahirotatsuta/defence-ai14) の保存版1を1回開始した。15:36:09 JST時点running、API failureMessageは空。成功/失敗の原票はまだ回収していない。起動中Output照会は15:36:25 JST時点0ファイル/ログ0 bytesで、これを診断成功や実対戦0の証明とは扱わない。

ユーザーがFull accessへ変更後に続行を指定。現在セッションの環境指示がdanger-full-access/approval neverとなったことを確認し、その権限で作業した。ユーザー設定ファイル変更0、モデル設定変更0。

## 確認できた内容

- 実装保存コミットcc0e075。更新したlatest_preflight.jsonを除き、保存済み42成果物のSHA/サイズが一致。
- 新しい事前照会でInput defence-ai4保存版2/defence-ai11保存版1のcomplete、自己Notebook全一覧にdefence-ai14がないことを再確認。
- POSTは1回、kernel ID 136744924、versionNumber 1。サーバー保存版のCPU/Private/Internet Off/TPU Off/Input2点/4コードセルSHAがローカル固定計画と一致。
- sessionTimeoutSecondsは開始要求10800秒。各試合600秒、行動3秒、RSS7.5GiBは元の固定Notebookで検査する。保存metadataの項目と開始要求の上限値を区別する。
- 固定plan_id `a1faae023eb132ccdc4dcd5baeee419dbbd6f19fee3966886cafe122c61f9931`。
- request SHA `f24a2c74d55a0cc73eb893d75ecd82adfd87be06cc9cde963a7c6e88fc580549`。
- [開始API報告](api_launch/launch_report.json)、[実保存metadata](api_launch/saved-metadata.json)、[実保存Notebook](api_launch/saved-notebook.ipynb)、[起動状態](api_launch/startup-status.json)。

## 次の確認

保存版1の終了状態をGETで確認し、成功/失敗とも `kaggle_nb/fetch_kernel.py` で出力とログを回収する。Outputの `cpu_tf1_diagnostic_...` と固定manifestを照合し、16試合の欠損/エラー、全SHA、通常Aの原票一致、初変更前のNN/観測/物理/RNG、targetのみ変更、観測ミサイルtarget、合計3秒/メモリを再検査する。

post_once.lock/launch_report.jsonは開始の証拠なので削除しない。追加Import/Save & Run All/POST再送は不要。実診断の成功・性能改善・提出互換性はまだ未確認。160試合探索を先行せず、固定L50/ZIPと正式no_candidate_selectedを維持する。
