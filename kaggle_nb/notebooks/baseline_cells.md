# ベースライン実測用 Notebook セル

Kaggle Notebook に貼り付けて上から順に実行する。**GPUは使わない**ので GPU クォータは消費しない。

## Notebook 側の設定（右ペイン）

| 項目 | 値 |
|---|---|
| Accelerator | **None (CPU)** ← GPUにしないこと |
| Internet | **On**（git clone と pip に必要） |
| Add Data | `masahirotatsuta/asrc-simulator-dist` |
| Secrets (Add-ons → Secrets) | `GITHUB_TOKEN` を有効化 |

## 所要時間とサンプル数

2026-09-09 の実測で、4並列時の実効速度は **1試合あたり約24秒**（60戦を24分）。

| N（陣営ごと） | 1組あたり | 3組の合計 | 所要時間 |
|---|---|---|---|
| 10 | 20戦 | 60戦 | 約25分 |
| 30 | 60戦 | 180戦 | 約1.2時間 |
| **100** | **200戦** | **600戦** | **約4.1時間** |

**無人で回すなら N=100 を推奨。** 今年は TIMEUP による引き分けが半数近くを占めるため、
200戦回しても決着するのは 90〜110 戦程度。勝率の95%信頼区間はおよそ ±10ポイントになり、
「BenchMark 同士が本当に 50% か」を判定できる水準にちょうど届く。N=30 では決着30戦程度で
±18ポイントとなり、判定できない。

CPU セッションの上限は12時間なので 4時間なら余裕がある。**Save & Run All (Commit)** で
実行すれば、ブラウザを閉じても最後まで走り、出力も版として残る。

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
N  = 100  # 陣営ごとの対戦回数。1組あたり2N戦、3組で6N戦。N=100 で約4.1時間

runs = [
    ("benchmark_vs_benchmark", "Agents/BenchMark",      "基準線。50%付近になるはず"),
    ("simpleagent_vs_benchmark", "tutorial/SimpleAgent", "教材の最小ルールベース"),
    ("myagent_vs_benchmark",   "Agents/MyAgent",         "現状の提出候補(中身はBenchMarkと同一)"),
]
# 補足: Agents/MyAgent は配布時点で Agents/BenchMark と完全に同一(diff で確認済み)。
# したがって1組目と3組目は同じ仮説「同一エージェント同士なら勝率50%」の独立した反復であり、
# 合算すると決着ベースで約200戦分のサンプルになる。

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

**Save & Run All (Commit)** で実行していれば出力は自動的に版として残る。ローカルで回収する。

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
  2026-09-09 の初回実測では決着20戦中6勝（30%）だったが、サンプルが少なく
  二項検定で p≈0.12 と有意ではなかった。N=100 はこれに決着をつけるための試行回数。
- Red/Blue で偏りが出る場合は陣営そのものに有利不利があることを意味し、
  それ自体が戦術設計に効く発見になる。各陣営の行も必ず見ること。
- **勝敗数の合計が試合数と一致していること**を確認する。一致しなければ集計が壊れている
  （初回は配布版 validator.py の引き分け未計上バグでここが合わなかった）。
- `simpleagent_vs_benchmark` は教材が「3戦全敗」と書いている水準。勝率は低いはずだが、
  **`error` が 0 であること**が最も重要（負けていてもプログラムとして正しく動いていれば投稿できる）。
- `900秒以内` の比率と自陣営命中率が、今年のスコア構造で伸びしろのある指標。


---

# RuleBasedV1 の検証と役割配分の掃引

`Agents/RuleBasedV1` を実装したあとの手順。セル1〜3（環境構築）は上と同じ。

## 実行は2段階に分ける

| 段階 | 実行するセル | 実行方法 | 所要 |
|---|---|---|---|
| **1. 疎通確認** | 1〜3, 4' | **対話実行（Save Version しない）** | 約10分 |
| **2. 掃引** | 1〜3, 4', 5' | **Save & Run All (Commit)** | 約3.5時間 |

分ける理由は、失敗に気づくまでの時間が違うから。対話実行なら数分で気づいて直せるが、
Save & Run All だと**3.4時間走り切ってから失敗が分かる**。

`RuleBasedV1` の `agent.py` はシミュレータ上でまだ一度も動いていない（ローカルで
検証できるのは `__init__.py` の Policy の条件分岐だけで、`makeObs` のキー名や
`AltitudeKeeper` の使い方は ASRCAISim1 が無いと確かめられない）。初回は何か落ちる前提で臨む。

**注意: Save & Run All は完全に新しいコンテナで最初から実行し直す。** 対話セッションで
作った `/tmp/venv310` は引き継がれないので、セル2の環境構築（約4分）もやり直しになる。
セル4'（疎通確認）は Save & Run All のときも残しておくとよい。5分余計にかかるが、
掃引の前で失敗してくれるガードになる。

エラーが出たら直してプッシュし、セル1の `git pull` で反映する。対話セッションは
そのまま使い回せる（セル2の環境構築はやり直し不要）。

## セル4' — まず疎通確認（エラー0件が最優先）

```python
%cd /kaggle/working/defence-ai
import os
os.environ["OMP_NUM_THREADS"] = "1"; os.environ["MKL_NUM_THREADS"] = "1"
PY = "/tmp/venv310/bin/python"

# Policy ロジックの単体テスト（ASRCAISim1 不要・数秒）
!{PY} tests/test_rulebased_v1_policy.py

# 10戦だけ回してエラーが出ないか見る（約5分）
!{PY} kaggle_nb/run_matches.py \
    --myagent-module-path Agents/RuleBasedV1 \
    --num 5 --jobs 4 --json-out /kaggle/working/smoke_rulebasedv1.json
```

**`error` が0件であることを確認してから次へ進むこと。** エラーが出たまま掃引すると
4時間を無駄にする。

## セル5' — 役割配分の掃引

```python
%cd /kaggle/working/defence-ai
!{PY} kaggle_nb/run_sweep.py \
    --param numAttackers --values 0,1,2,3,4 \
    --num 50 --jobs 4 \
    --out-dir /kaggle/working/sweep
```

5水準 × 100戦 = 500戦で **約3.4時間**。

**比較指標は勝率ではなく平均スコア。** コンペのスコアはそのまま平均スコアの合計であり、
引き分けも0.5点として寄与する。勝率は決着した試合しか使えず、今年は4割が引き分けなので
情報を捨てることになる。平均スコアなら全試合を使えて標準誤差も小さい
（実測のばらつきから100戦で SE≈0.018）。

スクリプトが最良水準と2位の差を SE 単位で表示する。差が 2SE 未満なら
`--num` を増やさないと区別できない。

## 読み方

| 見るもの | 意味 |
|---|---|
| **エラー件数** | 0でなければ他は見ても意味がない |
| **平均スコア** | 最重要。BenchMark 同士の基準値は 0.4931 |
| **引き分け率** | BenchMark 同士は39%。ここが下がっていれば「決着させる」方針が効いている |
| 命中率 | BenchMark は 0.033（撃墜機の残弾を除いた実態値）|
| 勝敗 | 参考。決着した試合だけの情報なので平均スコアより不安定 |

平均スコアが 0.5 を超えていれば BenchMark に勝ち越している。
