# Claude Code・別エージェントへの引き継ぎ

更新日: 2026-11-13。共通ルールの正本は[AGENTS.md](../AGENTS.md)と[RULES.md](RULES.md)。
会話の推測より、完了票・保存版・コード・SHAを優先する。
以前の全文は[変更前原本](../experiments/2026-11-12_next-strategy-budget/AGENT_TRANSFER_before_20261112.md)に保存した。

Claude Codeへ貼り付ける短い開始文は[CLAUDE_START_HERE.md](CLAUDE_START_HERE.md)。同じMacの既存リポジトリを開き、再開時に残時計を確認する。

## 最初の作業

1. [HANDOFF.md](HANDOFF.md)を読み、半減案不採用・R0新版実ZIP7完了・旧CPU2件の受付不明を把握する。
2. `git status --short --untracked-files=no`を確認する。既存変更・未追跡原票・POST lockを削除しない。
3. `python3 tools/handoff_status.py --verify-local`で小さい完了票と主要ローカル成果物を照合する。
4. 次に行う作業を一つ決める。完了済みの`prepare.py`/`supervise.py`/`finalize.py`を状況確認目的で再実行しない。

上の確認scriptはstdlib・読取り専用。MLライブラリ、Kaggle API、学習/対戦/POSTを起動しない。
スクリプトの合格は全原票の再監査や新しい提出互換性の保証ではない。半減研究の3,206原票は専用完了票で検査済みだが、このscriptは小さい証拠鎖と指定成果物だけを再照合する。D0のレビューZIP/全派生表/HTMLのSHAも確認するが、1503原票の再走査は専用検査器の役割。

## 同じMacの同じ作業場所で引き継ぐ場合

作業場所は `/Users/masahiro/dev/defence-ai`。ここにGit履歴・重み・回収原票・専用Sourceがある。
別コピーをDesktop/Documents/iCloud配下へ作らない。既存の`.venv`はPython3.10だが、ASRCはローカルで動かさない。

- `CLAUDE.md`は共通指示と短い現在地を読み込む入口。共通ルールをClaude専用に複製しない。
- API認証は既存の環境変数やgitignore対象`.env`。値を会話・ログ・Notebook・Gitへ転記しない。
- GitHubの認証は既存のSSH設定を使用。鍵・トークンをリポジトリへ移さない。
- 保存版Input/実行枠/配布版は、新しいPOSTの直前に実APIで再確認する。

## 別マシンやGitHub cloneで再開する場合

Gitにない成果物が必要になる。元のMacを残してから、必要なものをSHA付きで移す。
API認証とSSH鍵は、データ転送ZIPやGitへ含めず別途設定する。

| 必要なもの | 取得元・正本 | 確認方法 |
|---|---|---|
| R0/Ctrain/Pmixの実ZIP | Kaggle `masahirotatsuta/defence-ai504` v1 Output `pmix_candidates/` | native Sourceの`source_manifest.json`中`bindings.weights`のZIP/13member SHA |
| 固定Source531 ZIP | `masahirotatsuta/defence-ai531` v1 Output | SHA `2b3278da759ffcf47918ff19b2ced589b446e33d5fa7789408df89c457cd69f2` |
| Python3.10 runtime・H4・BenchMark | `masahirotatsuta/defence-ai226` v1 Input | bundle manifestと全member SHA |
| A25/B26 | `masahirotatsuta/defence-ai270` v1 Input、ローカル実験用ZIP | Sourceのopponent binding、重みSHA、全member SHA |
| C0参照ZIP | `masahirotatsuta/defence-ai295` v1 Output | `helpers/c0_reference.py`が旧回収票/CRC/13memberを検査 |
| v1.2.0 Linux wheel | private Dataset `masahirotatsuta/asrc-simulator-v120-20261105` v1 | 同名同版でもbytesが違う。9wheelのSHA/installed bytesで判定 |
| 配布全体ZIP | ローカル `zip_data/simulator_dist_v1.2.0.zip` または正規配布 | SHA `5dbb73bb23f0e54cb33da6b42d5986ce13f72b64c60dc913581b1e9b18fff4bc` |
| 現在のready ZIP | `submissions/learnerr0_v120_20261112_ready.zip` | SHA `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、4,538,975bytes/13 flat。11/5・11/11と同一bytes、新版実ZIP7完了 |
| 不採用の半減候補 | `experiments/2026-11-12_residual-half/candidate/SwitchResidual_half_candidate.zip`、Source615 v1 Output | ZIP SHA `1e270116590d25fa20af032bf5a17843d2c0d382947a0bb067382a3dbe2867ff`。提出用と取り違えない |
| 半減研究の最終レビュー | `experiments/2026-11-12_half-performance/artifacts/half_residual_20261112_final_review.zip` | SHA `9c3c9356b014655126758defd482bca80e18a8457fa9d382b1e4fe4be6ea3bed`、8,336,231bytes |
| 全原票・seed監査原本 | 元Macの`experiments/`、または対応Kaggle保存版Output | 各`inventory.json`/完了票/SHA。失敗版も保持 |

`kaggle_nb/fetch_kernel.py --help`で既存回収器の使い方を確認する。回収先は新しい場所にし、
既存の完了票・POST lockを上書きしない。status 404やInputが使えることを「全回収済み」へ変換しない。
InputとGitの取得だけで、過去の完全seed監査や全原票検査を再現できたとは主張しない。
不足する原本があれば、その検査を未確認のまま閉じる。

## 再開の優先順位

**期限内のG1性能票は設計完了、まだ実行しない**: [新正本](../experiments/2026-11-13_g1-deadline-performance/design.md)。新資源×1.5では探索160＋独立360の仕事量だけで理想3並列23.8965hなので、元期限へ全採用工程は入らない。探索160→全回収/独立監査→同一R0出力の17h票に絞り、有望でもG1採用/追試360/実G1ZIP7は未解放。準備開始の最終時刻11/13 09:57:41 UTC/18:57:41 JST、元期限11/14 02:57:41 UTCは不変。最初に新フォルダの`admission.py`で全17hの残時計を確認する。以後は新Notebook/統計/全回収scriptの凍結、変更分seed閉鎖、fresh Input/live3枠と二重の残時計/保持確認が必要。追加retry0（Source/CPU各1回消費済み）。設計8MiBのみ発効で現在16479458033bytes、後半448MiBは未発効提案（追加後16949220081bytes/16GiB）。旧320MiBを精算せず、旧492MiB提案も流用しない。旧85seed予約と160カード/採否式/Source655は不変。実行/POST/新GPU/学習0。以下の古い「予算再予測が次」は完了時点の履歴。

**G1 native12/資源20も完了**: [正本](../experiments/2026-11-13_g1-native-resource/result.md)。Source655不変、主32戦error0・796原票27439844bytes、64厳密NN replay/別幾何・状態/Decimal得点/全SHAが合格。INTERCEPT262・guard自己MWS25・担当不一致/複数介入0。実完走34戦の旧R0単独2戦は除外。663〜666の失敗（型誤認/管理グループ誤起動/C0 helper漏れ）と原票を保持し、全回収済み。現在状態はcompletion.json/watch_final_state.json。完了controllerを再起動しない。レビューZIPはコード・小票・全原票SHA一覧・候補/R0を含み、全原票本体はローカル/Kaggle保存版へ保持。G1性能/実ZIP7は未確認、既存R0を維持。全保持16471069425bytes/16GiB（公開パッチ4MiB含む）、GPU73986.009秒/22h・元期限不変。全67h性能工程/492MiB精算案は未発効。次は新資源で全工程予算を再予測する。未使用72seed枠も別案へ流用しない。最新11/12 ready公開パッチ1621.3889847419027も別回収済みで、G1の点数や固定CPU標本と混同しない。


**D1完了更新**: [native確定解釈](../experiments/2026-11-13_d1-native-probe/interpretation.md)。Source649/native650〜653 v1、全8戦error0・219原票・16厳密replay。護衛MWS共有キーは6921観測すべて欠測。R0の指令33→Shot31、残2は承認待ちの被弾・死亡。相手側5件は未解明。D1を再実行せず、届く合法観測で任務切替の次案を設計する。保持予約は新精算後16097776369bytes/16GiB、GPU・絶対期限不変。以下のD0直後の記述は設計履歴。

**D0/D1は完了。次は届く合法観測で任務切替を設計する。** [D0結果](../experiments/2026-11-13_mission-trace-diagnostic/result.md)、[全160戦のHTML](../experiments/2026-11-13_mission-trace-diagnostic/mission_viewer.html)、[次計測の仕様](../experiments/2026-11-13_mission-trace-diagnostic/next_probe_spec.md)を読む。全274202入力・1280機体系列・320視点83332フレームを独立検査済み。D0解析/独立検査は元6h内に完了。再開時には期限経過のため、既検証成果物の梱包だけ別の1h以内の完了処理へ移した。96MiB拘束・GPU0/新対戦0、元時計は保持。原64MiB票と追加32MiB票を別保持。

護衛MWSは全入力0、配布C++にradarの有無で共有sensorが欠落する経路がある。D1では合法共有入口の欠測をnative確認済み。護衛自身の内部センサは未計測。通過指令3239→弾数減少3008は可変遅延で対応し、205は期待区間に減少なし、26は観測末尾で打切り。これを実Shot/Hitの完全な因果列と呼ばない。近接防衛の効果も未確認。

D0レビューZIPの正本は`experiments/2026-11-13_mission-trace-diagnostic/artifact_manifest.json`。全派生表とHTMLはZIP内にあるが、大きい元rawは元Mac/保存版に残す。Git cloneだけでは原票の再検査に足りない。`source_pins.json`と`case_sources.json`から回収先・受付/検査票を辿る。

**構造候補: 単一残差N1。** 2時間学習から全回収/独立追試/実ZIPまで76h40m、追加GPU4h、旧込み24h33m06秒。現22h/元期限では実行不可。25hへの変更案は承認済みではない。保持再配分後16GiB内の設計も未発効。残GPUだけを見て25分学習へ短縮しない。

今後の[作戦・学習案リスト](STRATEGY_BACKLOG.md)には優先度・既試行との差・初回検証・停止条件を記載した。Pmix/O1/半減等の不採用を未試行扱いしない。
半減のSource615/native12→資源20→探索160→R0実ZIP7は全199戦error0で完了。旧探索240を含む完了済みrunnerは起動しない。不採用による未開始追試へ別候補を差し込まず、未使用予約seedも流用しない。

## 時計・予算・自動化

- 全体192hの起点は `2026-11-06T02:57:41.860551+00:00`。
  絶対期限は `2026-11-14T02:57:41.860551+00:00`（JST 11/14 11:57:41）。移行・再起動で戻さない。
- 旧GPU消費込み73,986.009秒/79,200秒（22h）、残5,213.991秒。11/12のquota GETでも予約0を確認。quota窓が変わっても研究の既消費を消さない。
- 直近完了工程17,032,057,585bytes＋前分析32MiB＋D0 96MiBで、D1精算後の現予約16,097,776,369bytes/16GiB。
  N1の未発効再配分案は16,995,357,425bytes。提案額を現在の空き枠や実行許可へ変換しない。旧予算・STOP・失敗/重複原本を保持する。
- 192h/段階期限/将来分予約を再点検してから新工程を実行する。残余を新しい上限と誤認しない。
- 監視は30秒API/SSE/300秒無進捗対応・全回収の低負荷script。正常待機でモデルを定期起床させない。
- 上限やsource/seed/前段全回収ゲートをエラー回避のために緩めない。

## 旧494/495だけは受付不明

`experiments/2026-11-02_pmix-live-backend/watch_detached_cpu.py`が独立監視中。
直近の引き継ぎ確認ではPID22016。`tools/handoff_status.py`で現在のprocessとstateを読み取る。
PIDの数値だけで稼働や終端を断定せず、実processの引数・state・最終応答時刻を確認する。
別マシンへprocessは移らない。元の監視を維持するか、同時起動を避けて引き継ぐ。
受付不明のCPU2予約を、勝手に空きや終端へ変換しない。

新しいKaggle実行を開始する場合は、起動→監視→全API回収→独立検査を一組として行う。
今回のGitHub/文書更新だけを理由に学習・対戦・投稿を開始しない。

## 引き継ぎ時点の未コミット変更

2026-11-12開始時には古い`api_rate.json`1件と`terminal_cache.json`4件が変更されていた。
運用cacheは上書き/取消しをしない。投稿ログへの既存追記も保持する。
大量の未追跡原票はローカルに保持し、`git add .`で一括公開しない。

GitHubの同期方法・公開対象・監査結果は `experiments/2026-11-10_agent-handoff/` の記録を参照する。
