# 第3回の実行開始（2026-10-01）

**2026-10-01更新：保存版3の40戦を回収・原本検査済み**
エラー0、20対、3時間28分14秒。次は第4回40戦（未実行）、保存版3の再実行不要。
[回収結果](part3_recovery_result.md)。以下は開始時の記録。

「続きお願いします」の依頼を受け、準備済み第3回40戦を既存defence-ai12の保存版3で開始した。
2026-10-01 01:26:41 JSTに送信、01:27:21 JSTのAPIで `running` を確認。
完走戦数・実対戦結果は未回収。目安2〜4時間/全体6時間上限、重複実行は不要。

## 実行前後の照合

開始前のdefence-ai12は保存版2/第2回の実4セルと一致し、sessionは `complete`。
第3回Notebook/貼付4セル/固定計画/全埋込みコードSHA/runner SHAを照合した。
第1〜2回の保存済み1,490原本のサイズ/SHAを再検査し、確認済み88カードが固定計画の先頭88件と一致することを確認。
Inputの最新保存版はdefence-ai4=2、defence-ai11=1で計画どおりだった。

保存版3はPrivate・CPU・Internet Off。Inputは上記Output2点のみ。
seed26093020〜24の40戦。初回モデル生成/ロード/推論を含む3秒、7.5 GiB、最大4コア、
1試合10分、内部/外側6時間の上限を維持した。Notebookコードの変更はない。

前回と同じBearer認証の `POST /api/v1/kernels/push` を1回送信し、保存版3/kernel ID136498243を返却。
invalid各sources・errorは空。保存後のNotebook全4セルSHA、保存版、Input2点、
Private/CPU/Internet OffをAPIで再照合した。認証値は記録へ保存していない。
CLIの認証経路を使わず、fetch_kernel.pyの取得/認証関数を使用した。

request/preflight/実行前metadataとstatus/応答/保存metadata/status/reportの8原本は [part3_launch/](part3_launch/)。
requestは認証ヘッダを含めず、Notebookのコードと実行設定だけを保存した。
ローカルでは標準ライブラリの編集/照合/APIアクセスのみ。Ray・シミュレータは起動していない。

## 次の回収

対象は `masahirotatsuta/defence-ai12` 保存版3。終了後に `fetch_kernel.py` の取得関数を使う。
実保存4セル・run IDの `cpu_b42_l50_p3_` 接頭辞・分割番号3・計画SHA・全原本SHAを確認する。
実行中のAPIが旧第2回Outputを返しても、新しい40戦として扱わない。

成功・失敗のどちらも回収し、固定ローカル検査器で結果/時間/メモリ/全ログ/20対を再検査する。
正常完走の場合は `recover_part.py` に `--slug defence-ai12 --version 3 --part 3` を渡して保存する。
失敗時は原本を保持して原因と残数を確認し、成功カードを成績の都合で再実行しない。
第4回は第3回の原本回収・照合後に開始する。

第1〜2回88戦の確認を保持し、第3回の成功数を未確認のまま累計へ加算しない。
全4回168戦/84対の回収照合前は性能 `not_evaluable`。旧132カード/再現戦/疎通8戦を本評価へ含めない。
途中成績による打切り・追加・採用をせず、固定L50/提出ZIPを維持する。
