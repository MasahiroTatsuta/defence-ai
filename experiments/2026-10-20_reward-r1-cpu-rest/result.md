**全21戦完了・全体24疎通合格**：[確定結果](../2026-10-20_reward-r1-cpu-completion/result.md)。以下は接続時の記録。

# R0/R1 CPU残21戦の接続・全回収

ユーザー承認の残21疎通だけを、既定job2〜5（6/6/6/3戦）へ接続。初回295 v1の118原本を再監査してfirst_gateへ固定し、Input295 v1のnative原本SHAもofflineで照合する。

C0/R0/R1×H4/C0/A25/B26×赤青の24疎通から完了済みH4赤3戦を除いた固定21カード。元カード・順序・seed26110101・重み・cold3秒/RSS7.5GiB/CPU4・warmupなし・環境を維持。各3者は同CPU/fresh process、各組の原票を別block番号で保存し上書きを防止。監査器は相手C0/A25/B26の各固定SHAも照合する。

4実行を並行可能（最大5Notebook以内）。各Notebook8h、各試合1800秒の外側上限、6戦jobの比較timeout11100秒。出力leaseは元64/64/64/32MiB、失敗原本を保持。性能1770戦と投稿は起動しない。

軽量8件合格：元全カード/重み/制限不変、実4セル/helperSHA/初回ゲート/全件timeout、worker以外40helper不変、初回原本再監査、共通group監査器、2組receipt保存、性能job拒否、Input欠損拒否。ローカルML/Ray/native/API起動0（検査時点）。

起動後は各rest-j02〜j05のwatch_state.json、live/state.json、job01/recovery_report.jsonを参照。30秒GET/SSE/300秒無応答検出/caffeinateとCodexで終了・全回収・監査まで継続する。無応答なら旧原本・監視を残し同条件新規保存版へ再アップロードする。

ユーザーの速攻作戦情報は[次の仮説候補](../2026-10-20_rapid-offensive-note/result.md)へ記録し、今回条件へ混ぜない。
