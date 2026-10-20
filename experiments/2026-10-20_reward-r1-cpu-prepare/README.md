**2026-10-20追記**: 初回3戦は295 v1で全回収・監査合格。[確定結果](../2026-10-20_reward-r1-cpu-first/result.md)。Downloads確認も完了。残21/性能は未起動。以下は準備時点の記録。

# R0/R1 CPU公平比較の準備

今回は準備のみ。Kaggle/API/native/ローカルML/Ray起動は0。

```bash
.venv/bin/python -B experiments/2026-10-20_reward-r1-cpu-prepare/prepare.py
.venv/bin/python -B experiments/2026-10-20_reward-r1-cpu-prepare/verify_local.py
```

生成物は`binding.json`（確定候補）、`weights_manifest.json`（作業コピー）、`cards.json`（24疎通＋元1770性能カード）、`jobs.json`（段階の依存関係）、`campaign.json`、`build_manifest.json`、`verification.json`。初回Notebookは[kaggle_nb/notebooks/reward_r1_cpu_first.ipynb](../../kaggle_nb/notebooks/reward_r1_cpu_first.ipynb)。モデルはロードせずSHAでコピーした。

## 次に実行する範囲

1. 接続時にPrivate/CPU/GPUなし/Internet Off/固定image、Dataset v1、Input226/270/294各v1をlive確認する。今回この通信確認は行っていない。
2. 最初はseed26110101、H4赤のC0→R0→R1、計3戦だけ。同CPU・fresh process、全初期状態/RNG・hidden・NN・行動・公式得点・時間・RSSを記録する。現runnerは後続jobを拒否する。
3. 保存実4セル/metadata/全出力を`fetch_kernel.py`形式で全回収し、`audit.py <archive> --out <fresh receipt>`で独立照合する。API原本の回収・起動版へのbindingは、実行接続時に既存ランチャーへつなぐ。今回POST lock/実行版は割り当てていない。
4. 初回3戦の全回収後にのみ残21疎通を接続する。24戦はC0/R0/R1×H4/C0/A25/B26×赤青。今回、残21と性能1770戦は計画のみで実行コードへ解放していない。
5. 24戦の時間/圧縮bytes・Notebook準備費用から、探索24h/追試48h・全出力5GiB・空き10GiB・最大5Notebookで全固定件数が収まるか確認する。失敗原票と追加起動の費用も含める。予算不成立なら性能比較を始めず別計画を作る。
6. 主240→通過後に保留240＋BM30→探索全条件通過後に独立主600→保留600＋BM60。既定の`compare_scores.py`のseed単位SE/採否を維持する。後続runner/回収原票→集計器の接続は24疎通・予算確認後の工程。

## 新しい計時ゲート

各陣営の全公式応答を3秒未満、Policy factory時間＋最初の公式応答も3秒未満、RSS7.5GiB未満、CPU affinity4、warmupなしとする。初回のモデル読込みは公式応答から除外しない。Policy生成・公式応答を実測し、同じfactoryを追加実行しない。

reset/次step/native callback/ログ等を重複加算した旧上限は診断として保持し、採否へ使わない。このゲートは新規24戦の前に固定したもの。旧274の4.389秒不通過を後付けで合格にしない。`validate.py --time-out 3.0 --memory-limit 7.5`は不変。実環境の時間/RSS合格はまだ未確認。

## 監視時の追加作業（ユーザー指定）

CPU実測の監視を開始した時点で、`~/Downloads`の最新パッチ結果も確認する。以前回収した内容とのSHA/実行時刻を照合し、新しい原本だけ回収・比較する。今回は監視段階に入っておらず、Downloads確認は未実施。

省エネ指定を維持し、30〜60秒の状態監視はスクリプトに任せる。Codexへの取り込みは状態変化/エラー/完了中心。監視スクリプトとCodex自身の修正対応を区別して記録する。
