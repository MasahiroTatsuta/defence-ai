# 第5回 空戦AIチャレンジ — オープン部門

防衛装備庁×SIGNATE主催「第5回 空戦AIチャレンジ」オープン部門に、2026-09-05〜12-18 の約3.5か月参加した記録です。空戦シミュレータ ASRCAISim1 で編隊の戦闘機を操る Agent を、強化学習で作った方策（NN）と、合法な観測だけを使う小さな規則の組み合わせで作りました。学習と対戦評価は Kaggle の無料 CPU/GPU で行い、手元は GPU なし・8GB の Intel Mac でした。

**2026-12-26 に最終順位が確定し、プロジェクトを終了しました。**

## 最終結果（2026-12-26 確定）

| 項目 | 値 |
|---|---|
| 参加名 | maaaboo |
| 最終スコア | **1627.26311** |
| 最終順位 | **232位 / 438**（上位約53%） |
| 最終スコアの提出 | **LCD**（`learnerr0_lcd_v120_20261213_experimental.zip`、SHA `331fbedb…`。最後の公開2枠は ①LCR ②LCD、下の「段の記録」） |

- 目標にしていた入賞（上位10位）には届きませんでした。
- 学習済みNNだけの最初の提出（R0）は公開の点が約1545でした。規則を積んだ最後の2枠は、競技終了の直前（12/18 04:49）に LCR 1644・LCD 1649 で、最終スコア 1627.26 は LCD のものです。

## 取り組みの要点

- **課題の捉え方**：試合の記録を分解すると、勝敗はほぼ「どちらの戦闘機が先に相手の護衛対象機へ届いて落とすか」で決まっていました（片方だけが40km圏に届いた50戦は、例外なく届いた側の勝ち）。学習済みNN（R0）は相手の護衛対象機を観測できているのに向かっていませんでした（[レポート下書き](docs/report_draft.md)）。
- **NNは作り直さず、勝敗を決める一点だけを規則で差し替える**：R0 のNNは全成分でほぼ一様な乱択（エントロピーが最大値の97〜99.7%）だったので、目的のある選択に置き換える規則を1つずつ足しました。例：突破役1機を相手の護衛対象機の未来位置（周回軌道から推定、300秒先の誤差の中央値112m）へ直行させる S1a で、追試360戦の平均得点が .530 → .652。規則が使うのは自機・味方の観測と公開ルールだけです（v1.1.0 暫定ルールに合わせた）。
- **偶然を採用しない確かめ方**：同じ乱数・相手・色で基準と候補を対にして比べ、戦数・乱数・判定式は実行前にコードで固定し、探索 → 新しい乱数での独立追試 → 提出ZIPそのものの7戦（1手3秒・7.5GiB 以内の実測）の順に通ったものだけを使いました。差が 2SE 未満なら採用せず、エラーや欠損の試合は成功に数えません（「測り方」）。
- **公開の負け方を手元で再現する**：公開の試合を分析すると、約64%が1秒ごとに行動する相手で勝率35%でした。手元の評価相手（3秒ごと）ではこれを測れていなかったので、速攻型の相手（HS3・HK2）と設定を乱択する BenchMark（BMR）を手元に作り、3種の相手を同じくらいの重みで見る判定（J3）に切り替えました。
- **少ない資源で回し続ける自動化**：Kaggle API での投稿・監視・全出力の回収・独立検査を controller にまとめ、CPU 5件まで並列に流しました。300秒無応答の検出と同条件での再投稿、API 429 で止まった controller の自動再開、モデルを起こさない低負荷の監視を入れています（`kaggle_nb/`・`tools/`）。
- **記録と再現性**：1案ごとに `experiments/<日付>_<名前>/` へ設計・判定式・回収原票の台帳・結果を残しました。重み・提出ZIP・回収原票は2GB未満のZIPに分けて GitHub Release に置き、SHA の台帳だけを Git に入れています。
- **AIエージェントとの協働**：作業指示（[AGENTS.md](AGENTS.md)）・必須ルール（[docs/RULES.md](docs/RULES.md)）・引き継ぎ（[docs/HANDOFF.md](docs/HANDOFF.md)）を文書にして、Codex と Claude Code が会話の履歴に頼らず同じ作法で再開できるようにしました。作業ノウハウは [docs/CLAUDE_KNOWHOW.md](docs/CLAUDE_KNOWHOW.md) にまとめています。

規模：コミット約2,370、実験記録 491 dir（2026-09-05〜12-18）。

## 振り返り

- **うまくいったこと**：規則の積み上げは手元の判定で確かに効きました（S1a +.12、LC は L2 より +.05〜.07、LCD はさらに LC より +.03）。確かめ方を固定したので、効かなかった案（G1・S2・R1 など）も理由つきで捨てられ、その結果が次の案の形を決めました。
- **うまくいかなかったこと**：
  - 手元で上回った差が、公開の点では揺れの範囲を出ませんでした（LC 1623、L2 1616、LCR 1644、LCD 1649、最終 1627）。
  - 公開の主な相手（1秒ごとに行動し、護衛対象機を先に落とす競争になる相手）と手元の評価相手（3秒ごと）のずれに気づいたのは 12/01 の公開試合の分析で、それまでの手元の差では公開の負け方を測れていませんでした。公開の試合の分析をもっと早く始めるべきでした。
  - 1800点以上には NN 側の改善が要る見込みでしたが、GPU でのオフライン微調整（R1）は NN がほぼ動かず打ち切りました。
  - 1案に探索660戦＋追試880戦をかける作法は確かな反面、期間内に試せた案の数を限りました。

## 凍結時の状態（2026-12-18 JST）

- **公開の2枠：①LCR ②LCD**（ユーザーが投稿・選択。12/13 に ①L2 → LCR、12/14 夕方に ②LC → SPR、12/15 に ②SPR → LCD）。最後の回収（12/18 04:49）で、LCR は1644点（63戦で33勝30敗）、LCD は1649点（43戦で23勝20敗）。両方が枠にあった 12/15 23:16 からの同じ期間は2つとも16勝19敗で、公開の成績では分けられませんでした（[回収](experiments/2026-12-16_public-compare-lcd/result.md)）。
- **最終候補の案**（[案と根拠](experiments/2026-12-17_final-selection/proposal.md)）：2枠は ①LCR ②LCD のまま、1つなら LCD。手元の判定では LCD だけが探索・追試とも LC より上（`superior`、M +.038 → +.027、速攻型 68→97勝/160）、LCR は下回らない（`noninferior`）。LC・SPR には、この2つより上と言える材料が手元にも公開にもありませんでした。
- 提出用ZIP（SHA256）：LCD `learnerr0_lcd_v120_20261213_experimental.zip`（`331fbedb…`）、LCR `learnerr0_lcr_v120_20261212_experimental.zip`（`14f6caec…`）。どちらも実ZIP7（提出ZIPそのものの7戦）に合格（error0、1手最大 1.03秒／.654秒、RSS 1.13GB／1.10GB）。ZIP本体は下の Release `final-2026-12-18` にあります。
- 実行中のものはありません（Kaggle の controller・見張りは停止済み）。データはすべて GitHub（Git と Release）にあり、手元の作業フォルダが無くても復元できます。復元の仕方は「データの置き場所と復元」に書きました。
- 次のプロジェクトへ持っていく作業ノウハウは [docs/CLAUDE_KNOWHOW.md](docs/CLAUDE_KNOWHOW.md)（同じものを `~/dev/CLAUDE_KNOWHOW.md` にも置いた）。

## 測り方

学習済みのNN（R0）を土台に、合法な観測だけを使う規則を足し、毎回同じ作法で確かめてから採用しています。

- **12/05 から（判定J3）**：M＝.32×速攻型の相手（HS3・HK2）での差＋.32×BMRでの差＋.36×遅い相手（B26・A25）での差。探索660戦 → 通れば独立追試880戦 → 実ZIP7戦（提出ZIPそのものの検査）。最終の判定は、探索と追試の弱いほうです。
- 12/04 までは、B26・A25 での差を見て、探索540戦 → 独立追試720戦 → 実ZIP7戦でした（G2 は速攻型の相手も見る判定J2）。
- `superior`＝上回る、`noninferior`＝下回らない（悪化の歯止めつき）、`stop`＝打ち切り。差は得点（0〜1）の平均差です。どの提出用ZIPも、実ZIP7で1手3秒・7.5GiB以内を確かめています。

## 段の記録

### 12/03 まで（1つ上の段に規則を1つずつ足す）

| 段 | 足した規則 | 手元の判定（1つ上の段との差、追試） | 提出用ZIP（`submissions/`） | 公開の点（ユーザー提供・パッチ回収） |
|---|---|---|---|---|
| R0 | 学習済みNNのみ | 基準 | `learnerr0_v120_20261112_ready.zip` | 約1545 |
| S1a | 突破役1機を相手護衛の予測会合点へ向ける | +.12（[追試](experiments/2026-11-15_s1-confirmation/result.md)） | `learnerr0_s1a_v120_20261115_experimental.zip` | 1593（188戦） |
| P1 | 自陣へ入る相手機ごとに最寄りの支援機1機が迎撃 | +.026（[追試](experiments/2026-11-19_p1-confirmation/result.md)） | `learnerr0_p1_v120_20261120_experimental.zip` | 1658（18戦） |
| W1 | 突破役は残り2発以下なら護衛以外を撃たない | +.025（[追試](experiments/2026-11-20_w1-confirmation/result.md)） | `learnerr0_w1_v120_20261121_experimental.zip` | 1603（38戦） |
| D2 | 迎撃の担当を侵入航跡ごとに近い順2機に | +.018（[追試](experiments/2026-11-21_d2-confirmation/result.md)、探索は +.003） | `learnerr0_d2_v120_20261122_experimental.zip` | 1620（18戦） |
| W2 | 支援機も担当でない間は残り2発以下で護衛以外を撃たない | +.007（[追試](experiments/2026-11-23_w2-confirmation/result.md)） | `learnerr0_w2_v120_20261124_experimental.zip` | 1625（28戦） |
| Q1 | 支援機は接近速度300m/s未満の航跡（護衛を除く）を撃たない | +.003（[追試](experiments/2026-11-24_q1-confirmation/result.md)） | `learnerr0_q1_v120_20261125_experimental.zip` | 1598（213戦、12/10 に枠から外す、[回収](experiments/2026-12-08_public-compare-l2-return/result.md)） |
| L2 | 630秒以降、支援機1機を自軍護衛の前方に留める | −.003（[追試](experiments/2026-11-27_l2-confirmation/result.md)） | `learnerr0_l2_v120_20261128_experimental.zip` | 1616（133戦、12/12 22:40、[回収](experiments/2026-12-11_public-compare-lc/result.md)） |
| E1 | 相手護衛へは3次元距離40km以内でしか撃たない | +.005（[追試](experiments/2026-11-29_e1-confirmation/result.md)、探索は +.010） | `learnerr0_e1_v120_20261129_experimental.zip` | 1579（33戦、[回収](experiments/2026-12-02_public-compare-e1-patch-4/result.md)） |
| Q2 | 突破役も接近速度300m/s未満の航跡（護衛を除く）を撃たない | −.003（[追試](experiments/2026-11-30_q2-confirmation/result.md)、探索は +.003） | `learnerr0_q2_v120_20261130_experimental.zip` | 未投稿（控え） |
| S3 | 突破役は高度12,000m保持、高度10,000m以上なら相手護衛へ60kmまで撃つ | +.034（[追試](experiments/2026-12-02_s3-confirmation/result.md)、探索は +.037、`superior`） | `learnerr0_s3_v120_20261202_experimental.zip` | 1508（13戦で2勝11敗）→ 枠から外す |

### 12/04 から（速攻型の相手への負けを減らす）

| 案 | 中身 | 比べた土台 | 手元の判定（探索 → 追試の M） | 提出用ZIP（`submissions/`） | 公開の点 |
|---|---|---|---|---|---|
| G2H | S3G＋守り役を高度12,000mに保つ | S3G | `superior`（+.066 → +.089、[追試](experiments/2026-12-04_g2-confirmation/result.md)） | `learnerr0_g2h_v120_20261204_experimental.zip` | 1618（38戦で14勝24敗）→ 12/08 に枠から外す |
| **LC** | L2＋E2・EVF・PD・RC（下の表の4つ） | L2 | `superior`（+.068 → +.051、[追試](experiments/2026-12-09_lc-confirmation/result.md)） | `learnerr0_lc_v120_20261210_experimental.zip` | 1623（48戦で25勝23敗、12/14 04:05）。12/14 に外した |
| **LCR** | LC＋HG（速攻型を見たら守り役を早く高く置く）＋HR（突破役を高く保つ） | LC | `noninferior`（+.014 → +.013。速攻型 62→86勝/160、[追試](experiments/2026-12-12_lcr-confirmation/result.md)） | `learnerr0_lcr_v120_20261212_experimental.zip` | 1644（63戦、12/18 04:49）。枠① |
| **LCD** | LCR で、突破役が上がり始める時刻を60秒遅らせる | LC | `superior` → `superior`（+.038 → +.027。速攻型 68→97勝/160、[追試](experiments/2026-12-13_lcd-confirmation/result.md)） | 実ZIP7 合格（[結果](experiments/2026-12-13_lcd-zip7/result.md)）、`learnerr0_lcd_v120_20261213_experimental.zip` | 1649（43戦、12/18 04:49）。枠② |
| **SPR** | LCD＋突破役の先行（最初の200秒〈速攻型を見たら制限なし〉、突破役2機を高度12kmで相手護衛へ。高く速い相手とのすれ違いを最大45°横へ避ける） | LC | 試験660 `stop_SPR`（−.012、HS3 23→39勝/60 だが遅い相手で失点、[結果](experiments/2026-12-13_spr-screen/result.md)） | 実ZIP7 合格（[結果](experiments/2026-12-13_spr-zip7/result.md)）、`learnerr0_spr_v120_20261213_experimental.zip` | 1662（8戦、12/14 22:05）。12/15 に外した |

LC にまとめた4つの規則（それぞれ L2 に1つだけ足して測った値）：

| 規則 | 中身 | 判定（M） |
|---|---|---|
| E2 | 相手護衛へは30km以内でだけ撃つ | 探索 `superior`（+.015）→ 追試 `superior`（+.012）（[追試](experiments/2026-12-06_e2-confirmation/result.md)） |
| EVF | ミサイル警報（MWS）のある機体は、回避の向きを1秒ごとに決め直す | 探索 `noninferior`（+.018）（[探索](experiments/2026-12-05_evf-exploration/result.md)） |
| PD | 支援機は撃ったら背を向ける | 探索 `noninferior`（+.007、欠陥を直した PD2）（[探索](experiments/2026-12-06_pd2-exploration/result.md)） |
| RC | 低い相手戦闘機へは、相対距離（RNorm）.3以下まで撃たない | 探索 `noninferior`（+.018）（[探索](experiments/2026-12-06_rc-exploration/result.md)） |

- EVF・PD・RC の単独の追試は、4つをまとめた LC が追試でも `superior` になったので、12/10 に打ち切りました（ユーザー判断）。
- HG は L2 に足すと `superior`（+.034、速攻型 41→61勝/120、[探索](experiments/2026-12-09_hg-exploration/result.md)）でしたが、LC に HG だけを足した LCH は `stop`（−.003、[探索](experiments/2026-12-11_lch-exploration/result.md)）でした。負け方を調べて HR を足したのが LCR、LCR の弱点（上がり始めた突破役が撃たれる）を直したのが LCD です（[診断](experiments/2026-12-13_lcr-diagnostic/README.md)）。
- **公開の枠の経緯**：11/30 ①E1 ②Q1 → 12/02 ①L2 ②Q1 → 12/03 ①S3 ②Q1 → 12/03 21時 ①L2 ②Q1 → 12/05 ①G2H ②Q1 → 12/08 ①L2 ②Q1 → 12/10 ①L2 ②LC → 12/13 ①LCR ②LC → 12/14 ①LCR ②SPR → 12/15 ①LCR ②LCD。同じ期間の2枠の比べ方は各 `experiments/*_public-compare-*` にあります。
- **打ち切った案**：G1・F1・S2・N1・L1（手元の判定が `stop`）、R1（GPUでのオフライン微調整、NNがほぼ動かず `stop_R1`）、EVL（回避の turn、`stop_EVL`）、LCH（`stop_LCH`）。T1・L1H は、V3 で G2H が BMR に崩れた（−.183）ので起動しませんでした。各 `experiments/*/result.md` に理由を記録しています。

## わかったこと

- R0のNNは全成分でほぼ一様な乱択です（エントロピーが最大値の97〜99.7%）。効いた規則は、乱択を目的のある選択に置き換えたものでした（[診断](experiments/2026-11-22_n1-diagnostic/README.md)）。
- 公開の試合の約64%は1秒ごとに行動する相手で、勝率は35%でした（3秒ごとの相手には55%）。1秒相手との試合は、どちらが先に相手の護衛を落とすかの競争です（[診断](experiments/2026-12-01_public-opponent-diagnostic/README.md)）。手元の B26・A25 は3秒ごとで競争をしないので、12/03 までの手元の差では公開の負け方を測れていませんでした。
- 手元の速攻型の相手（HS3＝S3の提出ZIP、HK2＝その突破役2機版）は、公開の1秒ごとの相手の水準・時刻・並びをよく再現しました（[V2](experiments/2026-12-03_v2-screen/result.md)）。BMR（設定を乱択する BenchMark）は、S3の系統の崩れを再現しました（[V3](experiments/2026-12-05_v3-screen/result.md)）。そこで12/05 から、速攻型・BMR・遅い相手の3つを同じくらいの重みで見る判定J3にしました。
- 速攻型の相手に負ける原因は、守り役が低くて撃てないこと（HG で改善）と、上がり始めた突破役が撃たれること（LCD で改善）でした。
- **見通し**：規則を積んだ LC は、手元で L2 より +.05〜.07 上、LCD はさらに LC より +.03 上でした。公開では揺れの範囲を出ませんでした（LC 1623、L2 1616、LCR 1644、LCD 1649）。1800点以上には NN 側の改善が要る見込みです（[見積もり](experiments/2026-11-21_next-design/design.md)）。

## 記録の読み方

プロジェクトは終了しています。読み直すときは `git clone git@github.com:MasahiroTatsuta/defence-ai.git ~/dev/defence-ai` で取り直し、必要なデータを下の Release から戻します。

1. [共通作業指示](AGENTS.md)・[必須ルール](docs/RULES.md)
2. [現在地と次の作業](docs/HANDOFF.md)
3. [判断の履歴](docs/decision_log.md)
4. [別環境への引き継ぎ](docs/AGENT_TRANSFER.md)

Claude Code向けの入口は[CLAUDE.md](CLAUDE.md)です。

## 環境

- ローカルはIntel Mac・8GB・GPUなし。ローカルではRayやASRCAISim1を起動しない。
- 実対戦はKaggle CPU、学習はKaggle GPU。評価条件は1手3秒以内・7.5GiB以内で、緩めない。
- Kaggle の同時実行はCPU 5件まで（2026年当時）。止まった controller は見張り（`tools/controller_supervisor.py`）が再開していました（凍結時は停止済み）。
- 配布は v1.2.0（`zip_data/simulator_dist_v1.2.0.zip`、Git対象外）。

## データの置き場所と復元

| 場所 | 中身 |
|---|---|
| `experiments/<日付>_<名前>/` | 1案ごとの設計・判定式・実行・回収・結果（`design.md`／`result.md`） |
| `docs/` | 引き継ぎ・ルール・判断の履歴・レポートの骨子 |
| `kaggle_nb/` / `tools/` | Kaggleの実行・監視・回収、状態確認・退避の道具 |
| `submissions/` | 提出用ZIP（Git対象外、SHAは各実験の `result.md` と `submissions/log.md`） |
| GitHub Release `archive-2026-09` / `archive-2026-10` | 9〜10月の回収原票（Git対象外、約14.4GiB）。台帳とseed索引は[experiments/2026-11-21_cold-archive](experiments/2026-11-21_cold-archive/README.md) |
| GitHub Release `runs-2026-11-24` / `runs-2026-11-26` | N1・W2・Q1・L1の回収原票・凍結ZIP・提出ZIP（台帳は[11-24](experiments/2026-11-24_run-archive/README.md)・[11-26](experiments/2026-11-26_run-archive/README.md)） |
| GitHub Release `runs-2026-12-09` | E2L・EVF・RC・PD2・EVL・LC の探索の回収原票（台帳は[12-09](experiments/2026-12-09_run-archive/README.md)） |
| **GitHub Release `final-2026-12-18`** | **凍結時に手元にあった Git 管理外のファイル全部**（回収原票・重み `checkpoints/`・提出ZIP `submissions/`・配布 `zip_data/`・`dist/`・`results/` など。`.venv` は除く）。台帳は[experiments/2026-12-18_final-archive](experiments/2026-12-18_final-archive/README.md) |
| GitHub Release `r1-data-v1` | R1の学習データ（4,981試合、台帳は[experiments/2026-11-22_r1-data](experiments/2026-11-22_r1-data/README.md)） |

- 重み・提出ZIP・回収原票などの大きいファイルはGitに入れない。2GB未満のZIPに分けてGitHub Releaseへ置き、SHAの台帳だけをGitに入れる（`tools/cold_archive.py`）。
- 期間中は、実装・試験・提出ZIP作成などの一区切りごとに commit・push し、そのたびにこの README の現在地と段の記録も最新にしていました（[AGENTS.md](AGENTS.md)）。APIトークンなどの秘密情報はコミットしていません。
