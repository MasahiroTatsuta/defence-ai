# 配布版1.1.0の差分移行・CPU疎通準備（2026-10-12）

移行とKaggle CPU用の7診断戦Notebookを準備した。ローカルの軽量検査は合格。
新版の実モデルロード・対戦・性能・提出互換性は未確認で、外部Dataset作成・Notebook開始は未実施。
診断7戦を性能測定に加えず、採用判断は行わない。正式 `no_candidate_selected` を維持する。

## 変更と保管

移行前をコミット `5aeecd6` に保存。旧Linux配布はgitignore対象
`zip_data/pre-v1.1.0-5aeecd6/dist/linux/` に分離した。
原zipは `zip_data/simulator_dist_v1.1.0.zip`、SHA
`d6eb53468bc570fdc7675603d0151b3107d41f02c5a256fda7b371f25ec06751`。
[事前監査](../2026-10-12_simulator-v1.1.0-audit/result.md)の61差分のうち55件を取り込み、6件の独自修正を保持した。
取り込み後に一部テキストの末尾空白等を整理したため、全件が配布と同一bytesという意味ではない。
[import_manifest.json](import_manifest.json)に変更前・配布・最終SHAと扱いを記録した。

- 本体ソース・ヘッダ・説明資料、r8モデル修正、common/HandyRL/MinimumEvaluation設定を更新。
- Linux wheel9個は同版・同名でも新SHAへ更新。ローカルではインストールしていない。
- HandyRLのmain/train/batcher/reward、Docker構築の独自修正6件をSHA一致で保持。
- Kaggle用の独自学習yaml3件は既存学習設定を保ち、護衛ランダム化部分だけ新版へ同期。
- H4・L50のAgent/重み・既存提出zipは保持。BenchMarkの実装も変更していない。

`src/fight.py` は公式新版の実行ロジックを採用し、終了後だけ独自 `diagnostics` を追加した。
公式スコアはHitイベントの命中数と撃墜機を含む全機残弾から求める発射数に基づく。
診断は同じ計数・時刻を使い、乱数・入力を変更しない。
旧トップレベルの `hit_rate` / `time_bonus` は復活させない。
`run_matches.py` は新診断スキーマを読んで平均/SEを求め、旧版との混合集計や非有限値を拒否する。
エラー・不明結果・異常終了を成功集計から除き、失敗だけの平均は未計測とする。

`setup.sh` は [v1.1.0配布manifest](../../kaggle_nb/distributions/v1.1.0.json) でInputを選別し、
検証済みwheel9個を `--force-reinstall --no-deps` で入れ直す。
新版Notebookは旧オフラインruntimeを復元後、同じ9個を `--no-index` 付きで更新し、
インストール済みPython・C++共有ライブラリ等の実bytesも新wheelと照合する。

## 次に実行するもの

[CPU疎通Notebook](../../kaggle_nb/notebooks/simulator_v110_cpu_smoke.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/simulator_v110_cpu_smoke_cells.md)。
[plan.json](plan.json)に入力・実行環境・カード、[build_manifest.json](build_manifest.json)にNotebook SHAを固定した。

| 項目 | 指定 |
|---|---|
| 新配布Input | 新規Private Datasetへ `zip_data/simulator_v1.1.0_kaggle_input.zip` を追加 |
| Input zip | 50,627,462 bytes、SHA `b8db5f52a703507a187e00e38d74623857ebc378bf241cf9a148f2301a764bc2` |
| 旧runtime/固定Agent Input | `masahirotatsuta/defence-ai4` 保存版2 Output |
| runtime SHA | `bfa5d8b11ca7356d56e96ed7c1126e3789302bc4f2b638bcb4d40d834835f816` |
| 既存提出zip SHA | `a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54` |
| Notebook | CPU・GPU/TPU Off・Internet Off・Private、最大3時間 |
| 行動/メモリ | 初回ロード込み3秒未満、RSS 7.5 GiB未満、CPU affinity最大4 |

既存Datasetを上書きせず、新規Datasetのslug/版を実行前に記録する。
旧bundleと同じKaggle imageが必須：
`gcr.io/kaggle-images/python@sha256:dafd4ce5668bbf1ad422e4c109e0f18c9623c3a7c7f48b0235f13142755c40b9`。
開始前と保存後に実image・CPU/offline/Private・Input版・4セルSHAを照合する。
現在のimage提供状況・Inputマウント成功は未確認。復元時のsystem fingerprint不一致は停止条件で、
最新imageへ勝手に切り替えない。

1. 入力・全SHAを確認して固定L50 zip/H4を展開する。
2. runtimeを復元し、新版wheelだけ再インストールする。
3. Python3.10/指定依存版・native bytes・FREE_VECTOR・重み有限値・必須4関数を検査する。
4. 下表を順に実行し、各原票・ログ・初回行動を含む時間/RSSを検査する。最初の1戦の合格後だけ残り6戦へ進む。

| Agent | 相手 | 陣営 | seed | 診断戦数 |
|---|---|---|---|---:|
| BenchMark | BenchMark | Red | 26101201 | 1 |
| H4 | BenchMark | Red / Blue | 26101202 | 2 |
| 固定L50 | BenchMark | Red / Blue | 26101203 | 2 |
| 固定L50 | H4 | Red / Blue | 26101204 | 2 |

モデルを事前warmupせず、厳密なモデルロードと新観測による初回推論は実試合で確認する。
検査器は指定Python3.10で動かし、公式スコア式・補数・命中率・勝敗・原票とseedを照合する。
失敗時は原票・ログ・summaryを保存して後続を停止する。
全7戦合格後だけ、新wheel入りオフラインruntime bundleを再梱包してOutputに保存する。
保存版回収後の独立原票検査が必要で、Notebook内の成功表示だけではCPU検証済みと扱わない。

旧bundleはTensorFlowのnumpy/typing-extensionsメタデータ競合2件を継承している。
既知2件だけを照合し、新たな競合は拒否する。提出サーバーそのものと完全一致するイメージの証明ではなく、
新版での実ロード・対戦・提出条件の残検査は続く。

## ローカル検証と未確認事項

- 新版移行テスト7件合格：公式fightとのAST一致、実run本体のスタブによるイベント命中/撃墜機残弾、
  タイムアウト時の陣営分離、診断/RNG不変、版別集計/SE/エラー除外、同版wheel/installed native bytes識別。
- Notebook4セルのfixture検査5群合格：入力復元、9wheel更新指示、7戦の接続、失敗後の停止、
  不正原票8例の拒否・固定Python3.10検査workerと引き分け境界。fixtureは実ASRC/torch/Rayを使っていない。
- 既存Policy軽量テスト合格。Python構文・JSON・shell構文・差分空白・参照リンクを確認。

ローカルの再生成・検査：

```bash
.venv/bin/python experiments/2026-10-12_simulator-v1.1.0-migration/build_notebook.py
.venv/bin/python tests/test_simulator_v110_migration.py
.venv/bin/python experiments/2026-10-12_simulator-v1.1.0-migration/verify_local.py
bash -n kaggle_nb/setup.sh
```

[fixture検査記録](local_fixture_verification.json)。実ASRC/Ray/torch・対戦・学習・外部POSTは0。
旧成績・旧アンカーを新版の実力へ加算しない。次は新Private Inputの作成と上記7戦の実行・回収検査。
新版の多数戦H4/L50基準再評価、必要なら再学習、NR1実験への接続はその後である。
