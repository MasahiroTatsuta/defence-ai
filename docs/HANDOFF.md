# 現在地・再開手順

更新: 2026-12-26 JST（**プロジェクト終了**）。

> **2026-12-26 終了**：最終結果が確定し、README「最終結果」に記録した（参加名 maaaboo、最終スコア 1627.26311〈LCD〉、**232位 / 438**）。README はポートフォリオ向けに「取り組みの要点」「振り返り」を足した完成版。残る作業は無い。

> **2026-12-18 凍結（ユーザー指定）**：公開の2枠は ①LCR ②LCD のまま終了。実行中のものは無い。Git 管理外のデータは全部 Release `final-2026-12-18` へ上げて照合した（台帳 [experiments/2026-12-18_final-archive](../experiments/2026-12-18_final-archive/README.md)）。手元の作業フォルダが無くても `git clone` と Release から復元できる。次のプロジェクトへの作業ノウハウは [CLAUDE_KNOWHOW.md](CLAUDE_KNOWHOW.md)。以下は凍結時点の記録。

2026-11-14〜12-06 の全項目（158項目）は [HANDOFF_HISTORY_20261206.md](HANDOFF_HISTORY_20261206.md)、それ以前は [HANDOFF_HISTORY_20261110.md](HANDOFF_HISTORY_20261110.md)。細かい経緯は [decision_log.md](decision_log.md) と各実行dirの README・result.md を読む（毎回全部は読まない）。

## 提出
- 公開2枠（ユーザーが投稿・操作）：12/13 に ①L2 → **LCR**、12/14 夕方に ②LC → SPR、12/15 に ②SPR → **LCD**。いまは **①LCR ②LCD**（12/18 04:49 の回収で LCR 1644.22・33勝30敗、LCD 1649.43・23勝20敗。12/15 23:16 からの同じ期間は両方 16勝19敗で分けられない、[結果](../experiments/2026-12-16_public-compare-lcd/result.md)）。SPR は外す前 12/14 22:05 に 1661.74・5勝3敗。
- 提出用ZIPは `submissions/`（L2: `learnerr0_l2_v120_20261128_experimental.zip` SHA 42157d50…、Q1: `learnerr0_q1_v120_20261125_experimental.zip` SHA 5a4cd865…）。**完全締切は 2026-12-18 23:59 JST**、入賞候補の提出物（レポート等）の締切は 2027-01-06（12/08 ユーザー確認）。これに合わせ、**最終ZIPの凍結を 12/15 23:59 → 12/18 12:00 JST へ移した**（残り12時間はユーザーの投稿と、投稿が失敗したときに前のZIPへ戻すための予備）。

## 測り方（L2 土台の候補、判定J3）
- M＝.32×速攻型（HS3・HK2）の差＋.32×BMRの差＋.36×遅い相手（B26・A25）の差。1 unit＝22戦（G：{土台,候補}×5相手×両色＋H：候補対土台×両色）。
- 探索660（30 unit・15job）→ `superior`／`noninferior` なら独立追試880（40 unit・20job）→ 最終＝弱いほう → 実ZIP7 → 提出候補。
- 手順の型：先頭jobの関門（全回収・Host独立検査・仕組みの確認）→ 残りを最大5並列。完了は `all_cases_completion.json` → `python3 -B analyze.py` → result.md・commit・push。

## 実行中（12/06 19:12 時点）
| dir | 状態 | 次 |
|---|---|---|
| [E2L探索](../experiments/2026-12-05_e2-exploration/result.md) | 完了 `superior`（M +.0145, t 4.19） | E2C の結果待ち |
| [EVF探索](../experiments/2026-12-05_evf-exploration/result.md)（L2対LF） | 完了 `noninferior`（M +.0183, t 1.50） | EVFC の結果待ち |
| [RC探索](../experiments/2026-12-06_rc-exploration/result.md) | 完了 `noninferior`（M +.0175, t 2.03） | RCC の結果待ち |
| [RCC](../experiments/2026-12-08_rc-confirmation/README.md)（seed 28322001〜040、期限12/13） | 12/08 13:30 に凍結・起動。ほかのどの controller にも枠を譲る | 通れば RCL実ZIP7（seed 28326001〜007） |
| [PD2探索](../experiments/2026-12-06_pd2-exploration/result.md) | 完了 `noninferior`（M +.0068, t 0.62） | PD2C の結果待ち |
| [PD2C](../experiments/2026-12-08_pd2-confirmation/README.md)（seed 28342001〜040、期限12/13） | 12/08 13:08 に凍結・起動。ほかのどの controller にも枠を譲る | 通れば PDL実ZIP7（seed 28346001〜007） |
| [E2C](../experiments/2026-12-06_e2-confirmation/result.md)（seed 28292001〜040） | 12/11 19:20 完了 **`superior`**（M +.0118, t 2.64）。最終 `superior` | E2 は LC に含まれるので E2L 単独の実ZIP7 は行わない（seed 28296001〜007 は未使用のまま） |
| [EVFC](../experiments/2026-12-06_evf-confirmation/README.md)（seed 28302001〜040、期限12/13） | 12/08 に slot_gate を入れて凍結し直し、10:45 に先頭jobを起動 | 通れば LF実ZIP7（seed 28306001〜007） |
| [LC探索](../experiments/2026-12-08_lc-exploration/result.md) | 完了 **`superior`**（M +.068, t 4.64、速攻型 31→49勝/120） | LCC の結果待ち |
| [LCC](../experiments/2026-12-09_lc-confirmation/result.md)（seed 28332001〜040） | 完了 **`superior`**（M +.0505, t 4.33）。最終 superior | LC実ZIP7 |
| [LC実ZIP7](../experiments/2026-12-10_lc-zip7/README.md)（`learnerr0_lc_v120_20261210_candidate.zip` SHA 27f0919d…、seed 28336001〜007、期限12/14） | 12/10 14:30 完了 **`actual_ZIP7_passed`**（7戦 error0、最大1手 .689秒、RSS 1.12GB）。`submissions/learnerr0_lc_v120_20261210_experimental.zip` | 提出枠の案 ②Q1→LC（投稿はユーザー） |
| [HG探索](../experiments/2026-12-09_hg-exploration/result.md) | 完了 **`superior`**（M +.0338, t 3.36、速攻型 41→61勝/120） | HG追試 または LCH（ユーザー判断） |
| [LCH探索](../experiments/2026-12-11_lch-exploration/result.md)（LC 対 LC＋HG） | 12/11 09:10 完了 **`stop_LCH`**（M −.0032, t −0.28。速攻型 47→48勝/120 で上乗せ無し）。EVFC・PD2C・RCC は 12/10 にユーザー判断で打ち切り | 提出候補は LC のまま。次の改善案を設計する |
| [LCR探索](../experiments/2026-12-11_lcr-exploration/result.md)（LC 対 LC＋HG＋HR） | 12/12 05:24 完了 **`noninferior`**（M +.0139, t 1.23。速攻型 54→65勝/120、仕組みの確認3つとも満たす） | LCR追試へ |
| [LCR追試](../experiments/2026-12-12_lcr-confirmation/result.md)（seed 28372001〜040） | 12/12 21:16 完了 **`noninferior`**（M +.0133, t 1.31。速攻型 62→86勝/160、B26 76→73勝/80）。最終 `noninferior` | LCR実ZIP7 |
| [LCR実ZIP7](../experiments/2026-12-12_lcr-zip7/result.md)（`learnerr0_lcr_v120_20261212_candidate.zip` SHA 14f6caec…、seed 28376001〜007） | 12/12 22:03 完了 **`actual_ZIP7_passed`**（7戦 error0、最大1手 .654秒、RSS 1.10GB。HG は7戦とも働かず LC と同じ動き）。`submissions/learnerr0_lcr_v120_20261212_experimental.zip` | 公開比較の案（LC から替えるかはユーザー判断） |
| [LCD探索](../experiments/2026-12-13_lcd-exploration/result.md)（LC 対 LCD＝LCR＋上昇の遅れ60秒、seed 28381001〜030、期限12/14 23:59） | 12/13 12:41 完了 **`superior`**（M +.0381, t 2.72。速攻型 42→70勝/120、相手の命中は減った）。[設計](../experiments/2026-12-13_lcd-design/design.md)・[診断](../experiments/2026-12-13_lcr-diagnostic/README.md) | LCD追試へ |
| [LCD追試](../experiments/2026-12-13_lcd-confirmation/result.md)（seed 28382001〜040） | 12/14 18:12 完了 **`superior`**（M +.0267, t 3.10。速攻型 68→97勝/160）。最終 `superior` | LCD実ZIP7 |
| [LCD実ZIP7](../experiments/2026-12-13_lcd-zip7/README.md)（`learnerr0_lcd_v120_20261213_candidate.zip` SHA 331fbedb…、seed 28386001〜007、slug `defence-ai-ldz`、期限12/17 23:59） | 12/15 04:20 完了 **`actual_ZIP7_passed`**（7戦 error0、最大1手 1.03秒、RSS 1.13GB）。`submissions/learnerr0_lcd_v120_20261213_experimental.zip`（[結果](../experiments/2026-12-13_lcd-zip7/result.md)） | 公開枠の案（投稿はユーザー） |
| [SPR の試験](../experiments/2026-12-13_spr-screen/result.md)（seed 28391001〜030） | 12/15 13:26 完了 **`stop_SPR`**（M −.0118, t −0.62。B26_A25 の歯止めを満たさない。HS3 23→39勝/60）。最後の job は回収の途切れ→取り直しで9時間遅れた（[incidents](../experiments/2026-12-13_spr-screen/incidents.md)） | 追試なし（seed 28392001〜040 は予約のまま） |
| [SPR実ZIP7](../experiments/2026-12-13_spr-zip7/README.md)（`learnerr0_spr_v120_20261213_candidate.zip` SHA 93a1b595…、seed 28396001〜007、slug `defence-ai-spz`、期限12/17 23:59） | 12/14 15:58 完了 **`actual_ZIP7_passed`**（7戦 error0、最大1手 .751秒、RSS 1.13GB、SPR は7戦とも働いた）。`submissions/learnerr0_spr_v120_20261213_experimental.zip`（[結果](../experiments/2026-12-13_spr-zip7/result.md)） | 公開枠の案（投稿はユーザー） |

- **見張り** `tools/controller_supervisor.py`（nohup で切り離し、ログ `experiments/2026-12-06_api-429/supervisor.log`）：一覧APIの失敗で止まった controller を300秒後に再開し、12/08 10:44 から RC・PD2・E2C・EVFC を同時に動かす（E2C・EVFC は slot_gate で一覧の呼び出しを減らす、[429の記録](../experiments/2026-12-06_api-429/README.md)）。**止めるときは `kill <pid>`**（タスクの停止は子の controller まで止める）。**止まっていたら**（repo root）：
  `nohup python3 -B tools/controller_supervisor.py --restart 2026-12-13_spr-screen --compact 2026-12-13_spr-screen --backoff 300 --max-per-hour 6 >> experiments/2026-12-06_api-429/supervisor.log 2>&1 < /dev/null &`（12/15 13:26 で見るものが無くなったので止めた。次に controller を立てたら dir を替えて立てる。controller の起動と同時に立てると state.json が無くて止まるので、controller の受理の後に立てる）
- **空き容量で止まったら（12/09）**：起動前の確認（空き12GiB、POSTの前）で止まった controller は、見張りが空き12.25GiB以上に戻るのを待って自動で再開する（`incident_*_disk_check_auto`）。空きはメモリ不足のスワップで12.0〜13.3GiBを揺れる。
- **空き枠の数え方（12/08）**：一覧の匿名行がちょうど3つで、どれも一度も実行されていない印なら空きと扱う（ユーザー確認、[addendum](../experiments/2026-11-02_pmix-live-backend/anonymous_idle_addendum_20261208.json)）。12/06 15:50〜12/08 09:50 は3つとも実行中と数えて最大2枠だった。12/09 17:50 に匿名行が4つに増え、4つとも実行中と数えて lcy1 の1件しか動かなくなった。ユーザーの「lcy1しか回っていない」で [addendum2](../experiments/2026-11-02_pmix-live-backend/anonymous_idle_addendum_20261209.json) を足し、ちょうど4つも空きと扱う。12/13 19:18 の spx1 拒否で5つになり、12/14 にユーザー確認「実行中0件」で [addendum3](../experiments/2026-11-02_pmix-live-backend/anonymous_idle_addendum_20261214.json)（ちょうど5つも空き）を足した。12/14 にユーザー「今後も一般化」で [一般化の記録](../experiments/2026-11-02_pmix-live-backend/anonymous_idle_general_20261214.json) を足し、一度も実行されていない印の匿名行は**数に関係なく空き**と扱う（別の形の匿名行が出たらユーザーに確かめる）。拒否は同時POSTの競合で起きる（12/14 03:20 の ldy19/spx3、18:37 の ldz2）。拒否された投稿を controller が見張り続けて完了を書かないときは、`runs/<job>_01/recovery_done.json` に `never_created_rejected_by_platform` を書いて controller を入れ直す（例：[LCD実ZIP7 incidents](../experiments/2026-12-13_lcd-zip7/incidents.md)）。数え方を変えたら、動いている controller を入れ直す（古いコードのまま数えるため）。
- controller が個別に止まっていたら、その dir で `python3 -B control.py`（POST済みは再POSTしない）。
- **回収が `lastRunTime` の食い違いで止まったら**：原票を消さずに `recovered_interrupted_<UTC>/` へ退避 → 同じ版のファイルだけを別の置き場へ取り直す → 退避分と bytes 一致を確かめて `recovered/files` に入れる → controller 自身の回収に記録・Host検査をさせる（例：[E2L result.md](../experiments/2026-12-05_e2-exploration/result.md)「途中の出来事」）。
- 空き容量：12/09 16:40 に約23GiB（起動前の確認は12GiB）。判定が出た探索6つの原票 2.64GB は Release `runs-2026-12-09` へ退避・照合して手元から消した（[記録](../experiments/2026-12-09_run-archive/README.md)）。次に足りなくなったら、判定が出た追試の原票を同じ手順で退避する（消すのはユーザーの了承後）。

## 次の作業
0. **最終候補の案（12/17）**：[proposal](../experiments/2026-12-17_final-selection/proposal.md)。最終2枠は今のまま ①LCR ②LCD、1つなら LCD。公開の同じ期間では分けられず（1秒相手には両方 .28）、手元では LCD だけが LC より上。決めるのはユーザー。12/18 04:49 の回収でも崩れておらず、案は不変。
1. **LCD**：探索・追試とも superior、実ZIP7 合格で提出可能（`submissions/learnerr0_lcd_v120_20261213_experimental.zip`）。手元の判定は4候補で最も確か。
1a. **SPR**：試験660 は `stop_SPR`。公開の枠②にあるが手元では LC より上と言えない。12/15 に枠②を SPR → LCD に替えた（ユーザー）。最終の候補は LC・LCR・LCD・SPR を同じ物差し（土台 LC の M）と公開の成績で選ぶ（凍結 12/18 12:00）。
1b. **LCR の公開比較**（投稿はユーザー）：提案は ①L2 → LCR（①LCR ②LC）。
2. 公開パッチ回収（①LCR ②LCD。前回 12/18 04:49 で LCR 33勝30敗・1644点、LCD 23勝20敗・1649点。Downloads の名前は回ごとに _1 から振り直されるので、recovered の番号に続けて保存する）。

## 守ること（詳細は AGENTS.md・RULES.md）
- seed・比較条件・3秒/7.5GiB・全回収/独立検査を緩めない。予約済み・未使用のseed（T1 2827xxxx、EVL追試 28282001〜/28286001〜、PD 28311003〜/28312001〜/28316001〜）は流用しない。
- 手元で ray を起動しない。v1.1.0 暫定ルール：自機・味方の観測だけを判断に使う。
- 監視は低負荷スクリプト。モデルを起こすのは完了・停止・新しいエラーだけ。一区切りごとに commit・push。
