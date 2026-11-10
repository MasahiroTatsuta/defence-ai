# Claude Code・別エージェントへの引き継ぎ

更新日: 2026-11-10。共通ルールの正本は[AGENTS.md](../AGENTS.md)と[RULES.md](RULES.md)。
会話の推測より、完了票・保存版・コード・SHAを優先する。

## 最初の作業

1. [HANDOFF.md](HANDOFF.md)を読み、R0維持・未完の新版実ZIP7戦・旧CPU2件の受付不明を把握する。
2. `git status --short --untracked-files=no`を確認する。既存変更・未追跡原票・POST lockを削除しない。
3. `python3 tools/handoff_status.py --verify-local`で小さい完了票と主要ローカル成果物を照合する。
4. 次に行う作業を一つ決める。完了済みの`prepare.py`/`supervise.py`/`finalize.py`を状況確認目的で再実行しない。

上の確認scriptはstdlib・読取り専用。MLライブラリ、Kaggle API、学習/対戦/POSTを起動しない。
スクリプトの合格は全4356原票の再監査や提出互換性の保証ではない。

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
| 現在のready ZIP | `submissions/learnerr0_e30_20261105_ready.zip` | SHA `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、4,538,975bytes/13 flat |
| 全原票・seed監査原本 | 元Macの`experiments/`、または対応Kaggle保存版Output | 各`inventory.json`/完了票/SHA。失敗版も保持 |

`kaggle_nb/fetch_kernel.py --help`で既存回収器の使い方を確認する。回収先は新しい場所にし、
既存の完了票・POST lockを上書きしない。status 404やInputが使えることを「全回収済み」へ変換しない。
InputとGitの取得だけで、過去の完全seed監査や全原票検査を再現できたとは主張しない。
不足する原本があれば、その検査を未確認のまま閉じる。

## 再開の優先順位

**第一候補: 固定R0のv1.2.0実ZIP7戦。** 元設計の `final_zip` カード7件と予約seed
`27853000..27853006`、H4/BM/C0両色＋同型戦を確認する。最初1戦を全回収後だけ残6へ進む。
R0自体のbytesを変えない。新しい最終ZIP用runner/回収器/独立検査はまだ未接続。
資源30や探索を、新seedの実ZIP7戦の代わりに数えない。

**第二候補: 追加学習で低下した理由の読取り診断。** 新版240戦・保存済み学習原票を利用し、
Ctrain/Pmixの両方がR0より低いことから仮説を分ける。混合相手だけやv1.2.0だけを原因と断定しない。
採否やseedを後から変えず、再学習は診断と全工程予算の設計から始める。

既存の探索240 runnerは完了済みで、新たに起動する対象ではない。独立追試540は候補なしで未起動。
その失敗条件を無視して、別候補へ差し替えたり追試を開始しない。

## 時計・予算・自動化

- 全体192hの起点は `2026-11-06T02:57:41.860551+00:00`。
  絶対期限は `2026-11-14T02:57:41.860551+00:00`（JST 11/14 11:57:41）。移行・再起動で戻さない。
- 旧GPU消費込み64,219.225秒/79,200秒（22h）、残14,980.775秒。追加3h×2群は残枠に入らない。
- 全将来の論理保持予約17,152,643,825bytes/17,179,869,184bytes（16GiB）。
  旧nativeの失敗・重複34,905,516bytes/共有128MiBを継承。旧予算・STOP・原本を変更しない。
- 192h/段階期限/将来分予約を再点検してから新工程を実行する。残余を新しい上限と誤認しない。
- 監視は30秒API/SSE/300秒無進捗対応・全回収の低負荷script。正常待機でモデルを定期起床させない。
- 上限やsource/seed/前段全回収ゲートをエラー回避のために緩めない。

## 旧494/495だけは受付不明

`experiments/2026-11-02_pmix-live-backend/watch_detached_cpu.py`が独立監視中。
2026-11-10確認ではPID22016、`detached_monitor_state.json`の`last_poll_utc`が更新されていた。
PIDの数値だけで稼働や終端を断定せず、実processの引数・state・最終応答時刻を確認する。
別マシンへprocessは移らない。元の監視を維持するか、同時起動を避けて引き継ぐ。
受付不明のCPU2予約を、勝手に空きや終端へ変換しない。

新しいKaggle実行を開始する場合は、起動→監視→全API回収→独立検査を一組として行う。
今回のGitHub/文書更新だけを理由に学習・対戦・投稿を開始しない。

## 引き継ぎ時点の未コミット変更

2026-11-10開始時には古い`api_rate.json`と`terminal_cache.json`3件、`submissions/log.md`が変更されていた。
運用cacheは上書き/取消しをしない。投稿ログの既存追記は内容確認後に保存する。
大量の未追跡原票はローカルに保持し、`git add .`で一括公開しない。

GitHubの同期方法・公開対象・監査結果は `experiments/2026-11-10_agent-handoff/` の記録を参照する。
