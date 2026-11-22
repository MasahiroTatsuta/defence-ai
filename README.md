# 第5回 空戦AIチャレンジ — オープン部門

ASRCAISim1を使う空戦AIの開発・学習・評価記録です（非公開リポジトリ）。最終ZIPの凍結は2026-12-15 23:59、締切は12/18 23:59。

## 現在地（2026-11-22）

学習済みのNN（R0）を土台に、合法な観測だけを使う規則を1つずつ足し、毎回「探索540戦 → 独立追試720戦 → 実ZIP7戦」の同じ作法で確かめてから採用しています。

| 段 | 中身 | 手元の判定 | 提出用ZIP（`submissions/`） | 公開の点（ユーザー提供） |
|---|---|---|---|---|
| R0 | 学習済みNNのみ | 基準 | `learnerr0_v120_20261112_ready.zip` | 約1545 |
| S1a | 突破役1機を相手護衛の予測会合点へ向ける | R0比 +.12（[追試](experiments/2026-11-15_s1-confirmation/result.md)） | `learnerr0_s1a_v120_20261115_experimental.zip` | 1579（93戦） |
| P1 | 自陣へ入る相手機ごとに最寄りの支援機1機が迎撃 | S1a比 +.026（[追試](experiments/2026-11-19_p1-confirmation/result.md)） | `learnerr0_p1_v120_20261120_experimental.zip` | 1658（18戦） |
| W1 | 突破役は残り2発以下なら護衛以外を撃たない | P1比 +.025（[追試](experiments/2026-11-20_w1-confirmation/result.md)、[実ZIP7](experiments/2026-11-20_w1-zip7/result.md)） | `learnerr0_w1_v120_20261121_experimental.zip` | 1627（13戦、[比較](experiments/2026-11-21_public-compare-patch-2/result.md)） |

- **提出2枠の案：** ①S1a ②W1（投稿と枠の選択はユーザーが行う）。
- **実行中：** D2（P1の迎撃担当を近い順2機に）の独立追試720。探索540は `noninferior`（W1比 +.003、ほぼ0）。[設計](experiments/2026-11-21_d2-design/design.md) / [探索結果](experiments/2026-11-21_d2-exploration/result.md) / [追試dir](experiments/2026-11-21_d2-confirmation/README.md)
- **並行：** 再学習R1（手元の4,981試合・334万手番の記録を使うオフライン微調整、GPU利用はユーザー承認済み）。台帳・学習コード・手元の小さな検査まで。[設計案](experiments/2026-11-21_gpu-retrain/design.md) / [データ台帳](experiments/2026-11-22_r1-data/README.md)
- **発見：** R0のNNは全成分でほぼ一様な乱択（エントロピーが最大値の97〜99.7%）。効いた規則は乱択を目的のある選択に置き換えたもの。次の規則案は、乱択のまま残る支援機の高度保持・位置取り。[診断](experiments/2026-11-22_n1-diagnostic/README.md)
- **見通し：** 規則の1段は公開で+15〜30点程度。1800点以上はNN側の改善が要る。[見積もり](experiments/2026-11-21_next-design/design.md)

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

- 重み・提出ZIP・回収原票などの大きいファイルはGitに入れない。2GB未満のZIPに分けてGitHub Releaseへ置き、SHAの台帳だけをGitに入れる（`tools/cold_archive.py`）。
- 実装・試験・提出ZIP作成などの一区切りごとに、commitしてpushする（[AGENTS.md](AGENTS.md)）。APIトークンなどの秘密情報はコミットしない。
