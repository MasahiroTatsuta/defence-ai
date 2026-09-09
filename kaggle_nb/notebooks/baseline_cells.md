# ベースライン実測用 Notebook セル

Kaggle Notebook に貼り付けて上から順に実行する。**GPUは使わない**ので GPU クォータは消費しない。

## Notebook 側の設定（右ペイン）

| 項目 | 値 |
|---|---|
| Accelerator | **None (CPU)** ← GPUにしないこと |
| Internet | **On**（git clone と pip に必要） |
| Add Data | `masahirotatsuta/asrc-simulator-dist` |
| Secrets (Add-ons → Secrets) | `GITHUB_TOKEN` を有効化 |

所要時間の目安は下記セル4で `--num 10`（1組あたり Red10戦＋Blue10戦＝20戦、3組で計60戦）の場合に
**50分前後**。Phase2 のログでは1試合あたりの計算時間が 832ステップで約132秒だった。

---

## セル1 — リポジトリを取得

```python
import os
REPO = "/kaggle/working/defence-ai"
if os.path.exists(REPO):
    %cd {REPO}
    !git pull
else:
    from kaggle_secrets import UserSecretsClient
    token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    !git clone https://{token}@github.com/MasahiroTatsuta/defence-ai.git {REPO}
    %cd {REPO}
```

## セル2 — 環境構築（validate モード）

`dist/` をリポジトリにコピーする必要はない。`setup.sh` が `/kaggle/input` 配下から
`asrcaisim1-*.whl` を自動検出して直接インストールする。

```python
!bash /kaggle/working/defence-ai/kaggle_nb/setup.sh validate
```

最後に表示される **torch 2.7.0 / pandas 2.1.4** を必ず確認すること。
ここがズレていたら評価環境と違う環境で測っていることになる。

## セル3 — 疎通確認（1戦だけ）

```python
%cd /kaggle/working/defence-ai
!/tmp/venv310/bin/python validate.py --num-validation 1 --make-log 0
```

`winner=` が表示され、エラーが出なければOK。

## セル4 — ベースライン実測

```python
%cd /kaggle/working/defence-ai
import os
# validate.py を4並列で回すので、各プロセスの torch は1スレッドに抑える
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

PY = "/tmp/venv310/bin/python"
N  = 10   # 陣営ごとの対戦回数。まず10で様子を見て、足りなければ増やす

runs = [
    ("benchmark_vs_benchmark", "Agents/BenchMark",      "基準線。50%付近になるはず"),
    ("simpleagent_vs_benchmark", "tutorial/SimpleAgent", "教材の最小ルールベース"),
    ("myagent_vs_benchmark",   "Agents/MyAgent",         "現状の提出候補(中身はBenchMarkと同一)"),
]

for name, path, note in runs:
    print("=" * 78)
    print(f"### {name}  ({note})")
    print("=" * 78, flush=True)
    !{PY} kaggle_nb/run_matches.py \
        --myagent-module-path {path} \
        --opponent-module-path Agents/BenchMark \
        --num {N} --jobs 4 \
        --json-out /kaggle/working/baseline_{name}.json
```

## セル5 — 結果をまとめて表示

```python
import glob, json
for p in sorted(glob.glob("/kaggle/working/baseline_*.json")):
    r = json.load(open(p))
    t = r["summary"]["total"]
    print(f'{os.path.basename(p):<42} '
          f'{t["win"]:>3}勝{t["loss"]:>3}敗{t["draw"]:>3}分  '
          f'勝率{t["win_rate"]*100:5.1f}%  '
          f'スコア{t["mean_score"]:.3f}  '
          f'命中率{t["mean_hit_rate"]:.3f}  '
          f'900秒以内 {t["sub900"]}')
```

## 実行後

Notebook を **Save Version** してから、ローカルで結果を回収する。

```bash
.venv/bin/python kaggle_nb/fetch_kernel.py \
    --slug <この notebook の slug> \
    --out /tmp/baseline_out \
    --include 'baseline_.*\.json$'
```

---

## 見るべきポイント

- **`benchmark_vs_benchmark` が 50% 付近にならなければ、計測系かパッチを疑う。**
  同じエージェント同士なので、初期配置のランダム性を均せば五分になるはず。
  Red/Blue で偏りが出る場合は陣営に有利不利があることを意味し、それ自体が重要な発見になる。
- `myagent_vs_benchmark` も中身が同一なので同様に 50% 付近が期待値。ズレたら
  `run_matches.py` か `fight.py` のパッチを疑う。
- `simpleagent_vs_benchmark` は教材が「3戦全敗」と書いている水準。勝率は低いはずだが、
  **`error` が 0 であること**が最も重要（負けていてもプログラムとして正しく動いていれば投稿できる）。
- `900秒以内` の比率と自陣営命中率が、今年のスコア構造で伸びしろのある指標。
