# 配布版1.1.0の確認（2026-10-12）

ダウンロードしたzipのREADMEは「バージョン: 1.1.0」。全7,187ファイルのCRC検査に成功した。
今回の更新はシミュレータの物理・観測・対戦条件・スコア集計を変更するため、
旧環境の成績を新環境の実力や提出互換性の根拠に流用しない。旧実験・重みは保持し、
次は新環境を別途構築してH4とLearner-50を再評価する。
今回は配布物の確認と記録のみ。現行の依存関係・Agent・重み・評価コードは更新していない。

## ファイルと検査範囲

- 入力: `/Users/masahiro/Downloads/simulator_dist.zip`。
- 保存コピー: `zip_data/simulator_dist_v1.1.0.zip`（gitignore対象）。
- zipサイズ: 187,818,818 bytes（約179.1 MiB）。
- SHA-256: `d6eb53468bc570fdc7675603d0151b3107d41f02c5a256fda7b371f25ec06751`。
- 確認時HEAD: `dc08e32`。開始時の追跡ファイル変更0。既存の未追跡の回収成果物は変更しない。
- 7,372項目（ファイル7,187、ディレクトリ185）、展開後合計280,024,817 bytes。
- zip全ファイル・Linux用新旧wheel内部ファイルを読み、CRCとSHAを確認。重複パス・絶対パス・`..`なし。
- 同じ相対パスの現行ファイルとは同一543、差分61、手元にない6,583。
  手元にないものは主に未展開のHTML等であり、新版で追加された証拠ではない。
  比較対象は独自修正を含む現行展開物で、旧配布zipそのものではない。
- zip内のPython134件をAST解析、JSON45件を解析。
  `simulator/doc/src/format/*.json`の5件はコメント付きDoxygen説明用で標準JSONとして解析不可。
  5件すべて現行ファイルと同一。CRC失敗や実行用設定の解析失敗とは区別する。
- Linux本体wheelの`ASRCAISim1/core/libCore.so`はELF64・x86-64（e_machine=62）。
  Intel Macでの実行確認は行っていない。

全ファイルのハッシュは[inventory.csv](inventory.csv)、差分は[diffs](diffs)、
検査条件とwheel内部比較は[manifest.json](manifest.json)に保存した。

## 実物で確認した変更と影響

| 対象 | 確認結果 | このプロジェクトへの影響 |
|---|---|---|
| Linux用wheel9個 | ファイル名・パッケージ版は据え置き、SHAは全9個変更 | 版表示だけでは新旧を識別できない。新wheelの再インストールとSHA記録が必要 |
| 誘導弾 | `EkkerMissile.cpp`の最接近係数が`-2*A.dot(B)`から`-A.dot(B)`へ変更。抗力近似も修正 | 旧軌跡・命中・得点の再現を新版に要求できない |
| 観測・航跡 | FREE_VECTOR追加、速度・角速度の種類変更、航跡マージ・UUID・死亡機共有を修正 | 同じ方策でも入力・標的追跡・行動が変わり得る。性能影響は未測定 |
| 機体・MatchMaker | direct加速度の範囲取得をロールレートから加速度へ変更、護衛初期ヘディング等修正 | オープン部門にも影響する変更。動作確認が必要 |
| 護衛対象 | `escorted_agent`新設、225〜275m/sと左右各0.5、両陣営独立。初期速度・方向にも反映 | common・MatchMaker・評価・学習設定を一緒に合わせる必要 |
| 命中・発射集計 | Hitイベントを直接計数し、死亡機の残弾も引いて発射数を計算 | 旧撃墜数近似と分母から変わる。旧平均スコアとの混合集計をしない |
| タイムアウト・引き分け | 代替行動を当該陣営に絞る、Draw表記とvalidator判定を統一 | 独自計測を保持しながら公式修正を取り込む必要 |
| 学習環境 | 古い専用factoryConfigReplacerを削除し、標準ラッパーと新設定へ移行 | 新wheelだけ導入して旧学習設定を残す構成を避ける |

勝者の公式得点は
`0.6 + 0.3 * (命中弾数 / 発射弾数) + 0.1 * min(1, max(0, 2 - 経過秒数 / 900))`。
発射0なら命中率項は0、敗者は`1 - 勝者の得点`、引き分けは双方0.5。
式の大枠は以前と同じでも、命中数・発射数の定義とシミュレーションが変わる。
READMEによれば護衛のRCS・IRの旧ランダム化は実際には反映されておらず、基準値固定だった。
したがって「新たにRCSが大きく変わった」とは判断しない。

`Agents/BenchMark`・`Agents/MyAgent`の配布6ファイル、`validate.py`、`src/utils.py`、
`dist/linux/requirements.txt`は現行と同一。rayの指定は引き続き`2.46.0`。
READMEのPython3.10・torch2.7.0等の評価条件も従来どおり。
BenchMarkのソースが同じでも、物理・観測が変わるため新環境の基準値は再測定する。

## 一括上書きで失われる独自修正

`src/fight.py`の新配布版は`details.hit_rate`と`details.time_bonus`を削除し、
こちらの独自項目`hit_rates`・`hit_rates_all`・`hitCounts`・`launchedMissilesAll`・`spentTime`等も持たない。
`kaggle_nb/run_matches.py`はこれらを参照する。単純置換すると値は欠損となり、
集計がNaNになったり時間内決着の標本が空になったりする。
新しいHitイベント由来の命中数・新発射数・経過時間を診断用に別途保存し、
旧項目と新項目の意味を明記して集計・Notebook内helper・原票検査を整合させる必要がある。
得点計算は新公式式を維持し、診断追加が方策・乱数へ影響しないことを検証する。

HandyRLの`main.py`・`handyrl/train.py`・`handyrl/batcher.py`・
`configs/R8_contest_agent_ruler_reward_models.json`は新配布版と現行が異なるが、
**新配布版は初回配布の`40531a8`と4件とも同一**。
これらの差は運営の新機能とは限らず、PYTHONPATH伝播・ray起動・学習・報酬などの
こちらの修正を消す差である。一括上書きしない。
独自の`*_kaggle.yaml`やNotebookに埋め込まれた設定もzipの更新だけでは追随しない。

wheel内Pythonの差は、`R8ContestTwoTeamCombatMatchMaker.py`の実コード変更以外は改行差のみ。
HandyRLUtilityのモデルPythonにAST変更は見つからなかった。
ただしC++共有ライブラリは変更されており、重みのCPUロード・観測空間・行動・制限の互換性は未確認。
既存Learner-50を捨てたり、再学習必須と決めたりせず、まず固定重みを新環境で検証する。

## 次の作業

1. 実装・依存変更の前に状態をコミット保存し、旧wheel・設定・実験原票を新配布から分離して保管する。
2. 新配布を別領域で展開し、common・本体/プラグイン・評価コード・学習設定を差分取り込みする。
   新しいKaggle Inputを版とSHAで固定する。既存実験が参照するInputを無断で差し替えない。
   同版wheelはforce-reinstallまたは新規venvで導入し、評価依存の指定版を維持する。
   現行setup.shの単純pip installと最初のwheel自動探索だけでは新旧の取り違えを防げない。
3. 新出力に合わせた計測・集計の軽量検査後、Kaggle CPUで1戦完走、続いて両陣営の疎通を確認する。
   H4・Learner-50のロード、初回行動を含む3秒、RSS7.5GiB、オフライン・zip条件を再確認する。
4. 同じ新環境でBenchMark/H4/Learner-50の基準を測り直す。平均スコア・SE・エラー数を報告し、
   旧環境と別集計する。必要性を判断した後に追加学習を検討する。
5. NR1の規則・旧事前計画は履歴として保持するが、旧軌跡アンカーを新版へそのまま接続しない。
   新基準が確認できてから、新環境のアンカー・事前計画を別途固定する。

今回はKaggle Dataset/Notebookのlive確認・更新・実行、学習、対戦、pip installは0。
投稿サーバーの実際の環境切替日とKaggle側の新配布反映状況は未確認。
CPU/提出条件検査が新版で完了したとは扱わない。正式`no_candidate_selected`は維持する。

再確認用（ローカルで標準ライブラリ解析のみ）:

```bash
python3 experiments/2026-10-12_simulator-v1.1.0-audit/audit.py \
  --zip zip_data/simulator_dist_v1.1.0.zip --repo . \
  --out experiments/2026-10-12_simulator-v1.1.0-audit
```
