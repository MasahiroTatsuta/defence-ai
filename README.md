# 第5回 空戦AIチャレンジ — オープン部門

ASRCAISim1を使う空戦AIの開発・学習・評価記録です（非公開リポジトリ）。最終ZIPの凍結は2026-12-15 23:59、締切は12/18 23:59。

## 現在地（2026-12-03）

学習済みのNN（R0）を土台に、合法な観測だけを使う規則を1つずつ足し、毎回「探索540戦 → 独立追試720戦 → 実ZIP7戦」の同じ作法で確かめてから採用しています。各段は1つ上の段に規則を1つ足したものです。

| 段 | 足した規則 | 手元の判定（1つ上の段との差、追試） | 提出用ZIP（`submissions/`） | 公開の点（ユーザー提供・パッチ回収） |
|---|---|---|---|---|
| R0 | 学習済みNNのみ | 基準 | `learnerr0_v120_20261112_ready.zip` | 約1545 |
| S1a | 突破役1機を相手護衛の予測会合点へ向ける | +.12（[追試](experiments/2026-11-15_s1-confirmation/result.md)） | `learnerr0_s1a_v120_20261115_experimental.zip` | 1593（188戦） |
| P1 | 自陣へ入る相手機ごとに最寄りの支援機1機が迎撃 | +.026（[追試](experiments/2026-11-19_p1-confirmation/result.md)） | `learnerr0_p1_v120_20261120_experimental.zip` | 1658（18戦） |
| W1 | 突破役は残り2発以下なら護衛以外を撃たない | +.025（[追試](experiments/2026-11-20_w1-confirmation/result.md)） | `learnerr0_w1_v120_20261121_experimental.zip` | 1603（38戦） |
| D2 | 迎撃の担当を侵入航跡ごとに近い順2機に | +.018（[追試](experiments/2026-11-21_d2-confirmation/result.md)、探索は +.003） | `learnerr0_d2_v120_20261122_experimental.zip` | 1620（18戦） |
| W2 | 支援機も担当でない間は残り2発以下で護衛以外を撃たない | +.007（[追試](experiments/2026-11-23_w2-confirmation/result.md)） | `learnerr0_w2_v120_20261124_experimental.zip` | 1625（28戦） |
| Q1 | 支援機は接近速度300m/s未満の航跡（護衛を除く）を撃たない | +.003（[追試](experiments/2026-11-24_q1-confirmation/result.md)） | `learnerr0_q1_v120_20261125_experimental.zip` | 1638（113戦、[回収](experiments/2026-12-03_public-compare-s3-patch-2/result.md)） |
| L2 | 630秒以降、支援機1機を自軍護衛の前方に留める | −.003（[追試](experiments/2026-11-27_l2-confirmation/result.md)） | `learnerr0_l2_v120_20261128_experimental.zip` | 1643（43戦、[回収](experiments/2026-12-03_public-compare-s3/result.md)） |
| E1 | 相手護衛へは3次元距離40km以内でしか撃たない | +.005（[追試](experiments/2026-11-29_e1-confirmation/result.md)、探索は +.010） | `learnerr0_e1_v120_20261129_experimental.zip` | 1579（33戦、[回収](experiments/2026-12-02_public-compare-e1-patch-4/result.md)） |
| Q2 | 突破役も接近速度300m/s未満の航跡（護衛を除く）を撃たない | −.003（[追試](experiments/2026-11-30_q2-confirmation/result.md)、探索は +.003） | `learnerr0_q2_v120_20261130_experimental.zip` | 未投稿（控え） |
| S3 | 突破役は高度12,000m保持、高度10,000m以上なら相手護衛へ60kmまで撃つ | +.034（[追試](experiments/2026-12-02_s3-confirmation/result.md)、探索は +.037、`superior`） | `learnerr0_s3_v120_20261202_experimental.zip` | 1508（2勝11敗・13戦、[回収](experiments/2026-12-03_public-compare-s3-patch-2/result.md)）→ 枠から外す |

- 判定はすべて最終 `noninferior` 以上（S1aは経路A、S3は `superior`）。各段の実ZIP7（7戦、1手3秒・7.5GiB内）に合格済み。差は得点（0〜1）の平均差。
- 公開の点は各段の最新のパッチ回収時点の値で、投稿時期と相手が違うので段どうしを直接比べない。同じ期間の2枠比較は各 `experiments/*_public-compare-*` を参照。
- **提出2枠：** **①L2 ②Q1**（12/03 21時 ユーザー決定・案A：①S3→L2に戻す。投稿はユーザー）。S3は手元の判定（B26・A25、3秒ごとの学習Agent）では探索・追試とも `superior` だったが、公開では13戦2勝11敗、掲載明細の1秒ごとに行動する相手に通算2勝14敗（Q1は.400、L2は.359）。手元のV1でも、設定を乱択するBenchMark（BMR）にだけS3がQ1より悪く（−.172、高く飛ぶ突破役が続けて落とされる）、同じ向きだった（[回収](experiments/2026-12-03_public-compare-s3-patch-2/result.md)）。それまでの経緯：11/30 ①E1 ②Q1 → 12/02 ①L2 ②Q1 → 12/03 ①S3 ②Q1 → 12/03 21時 ①L2 ②Q1。次のパッチ回収で原票がL2・Q1になったかを確かめる。
- **V1（完了・判定 `proxy_inconsistent`）：** 公開の約64%を占める1秒ごとの相手を手元で測るため、6腕を配布BenchMarkの設定違い3種と432戦で並べたが、公開の並び（S1a＞R0 等）はどの相手でも再現せず、勝率も.79（公開は.36）で弱すぎた（[結果](experiments/2026-12-03_v1-screen/result.md)）。
- **実行中：** V2（S3の提出ZIPとその突破役2機版を「速攻型の相手」として、公開と合うかを較正し、守り役〈L1・S3G〉が効くかを測る、336戦、1時ごろ完了の見込み）（[設計](experiments/2026-12-03_v2-design/design.md)・[実行dir](experiments/2026-12-03_v2-screen)）。
- **次の案（準備済み・未凍結）：** G2H＝守り役を、自機のミサイル警報が無い間、高度12,000mに保つ。速い相手の突破役は約12,000mで来るのに守り役は約2,000mにいて、ほとんど撃てていなかった（[守りの診断](experiments/2026-12-03_guard-diagnostic/README.md)）。判定J2は、公開の割合に合わせて速攻型の相手での差を.64、B26・A25での差を.36の重みで合わせる。土台（S3GかL1か）はV2の結果から、結果を見る前に固定した規則で決め、探索540→追試720へ進む（[設計](experiments/2026-12-03_g2-design/design.md)・[実装](experiments/2026-12-03_g2-source/README.md)・[探索dir](experiments/2026-12-04_g2-exploration/README.md)）。
- **打ち切った案：** G1・F1・S2・N1・L1（手元の判定が `stop`）、R1（GPUでのオフライン微調整、NNがほぼ動かず `stop_R1`）。各 `experiments/*/result.md` に理由を記録。
- **発見：** R0のNNは全成分でほぼ一様な乱択（エントロピーが最大値の97〜99.7%）。効いた規則は乱択を目的のある選択に置き換えたもの。[診断](experiments/2026-11-22_n1-diagnostic/README.md)
- **発見（12/01）：** 公開の試合の約64%は1秒ごとに行動する相手で、勝率35%（3秒ごとの相手には55%）。1秒相手との試合はどちらが先に相手の護衛を落とすかの競争で、こちらは約100秒遅い。手元の判定の相手（B26・A25）は3秒ごとで競争をしないので、ここ数段の手元の差がほぼ0でも公開の負け方は変わらなかった。公開明細の step は1秒相手との試合では1秒（以前の「1 step≈3秒・長い試合で負ける」は訂正）。[診断](experiments/2026-12-01_public-opponent-diagnostic/README.md)
- **見通し：** 規則の1段は手元で+.003〜+.03、公開ではぶれの中。1800点以上はNN側の改善が要る見込み。[見積もり](experiments/2026-11-21_next-design/design.md)

## 再開するとき

1. [共通作業指示](AGENTS.md)・[必須ルール](docs/RULES.md)
2. [現在地と次の作業](docs/HANDOFF.md)
3. [判断の履歴](docs/decision_log.md)
4. [別環境への引き継ぎ](docs/AGENT_TRANSFER.md)

Claude Code向けの入口は[CLAUDE.md](CLAUDE.md)です。会話履歴がなくても上記から再開できます。
状態の確認だけなら次を使います（対戦・学習・POSTはしません）。

```bash
python3 tools/handoff_status.py --verify-local
```

## 環境

- ローカルはIntel Mac・8GB・GPUなし。ローカルではRayやASRCAISim1を起動しない。
- 実対戦はKaggle CPU、学習はKaggle GPU。評価条件は1手3秒以内・7.5GiB以内で、緩めない。
- 配布は v1.2.0（`zip_data/simulator_dist_v1.2.0.zip`、Git対象外）。

## 置き場所

| 場所 | 中身 |
|---|---|
| `experiments/<日付>_<名前>/` | 1案ごとの設計・判定式・実行・回収・結果（`design.md`／`result.md`） |
| `docs/` | 引き継ぎ・ルール・判断の履歴・レポートの骨子 |
| `kaggle_nb/` / `tools/` | Kaggleの実行・監視・回収、状態確認・退避の道具 |
| `submissions/` | 提出用ZIP（Git対象外、SHAは各実験の `result.md` と `submissions/log.md`） |
| GitHub Release `archive-2026-09` / `archive-2026-10` | 9〜10月の回収原票（Git対象外、約14.4GiB）。台帳とseed索引は[experiments/2026-11-21_cold-archive](experiments/2026-11-21_cold-archive/README.md) |
| GitHub Release `runs-2026-11-24` / `runs-2026-11-26` | N1・W2・Q1・L1の回収原票・凍結ZIP・提出ZIP（台帳は[11-24](experiments/2026-11-24_run-archive/README.md)・[11-26](experiments/2026-11-26_run-archive/README.md)） |
| GitHub Release `r1-data-v1` | R1の学習データ（4,981試合、台帳は[experiments/2026-11-22_r1-data](experiments/2026-11-22_r1-data/README.md)） |

- 重み・提出ZIP・回収原票などの大きいファイルはGitに入れない。2GB未満のZIPに分けてGitHub Releaseへ置き、SHAの台帳だけをGitに入れる（`tools/cold_archive.py`）。
- 実装・試験・提出ZIP作成などの一区切りごとに、commitしてpushする（[AGENTS.md](AGENTS.md)）。APIトークンなどの秘密情報はコミットしない。
