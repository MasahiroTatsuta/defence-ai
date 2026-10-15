# 敗戦診断の読取り実装

2026-10-15着手、2026-10-16整備。事前計画は変更前コミット`2559af4`の
[固定計画](../2026-10-15_loss-driven-plan/plan.md)。**Kaggleでは未実行**。
現行H4/L50提出ZIP、重み、Agent、得点式、既存戦績は変更していない。

## 実装したもの

| ファイル | 役割 |
|---|---|
| `native_hooks.py` | 既存makeObs/deploy/control/Policy/NNを一度ずつ実行して記録。短絡した射撃条件は未評価 |
| `shadow.py` | LI1の60km/120秒侵入・同時刻1機割当、NR1の全成立集合内raw RNorm順位。行動変更なし |
| `truth.py` | 対戦側だけの真値軌跡、WeaponControllerのShot、Hit、Crash。Agentへ渡さない |
| `verify_pair.py` | 同CPU・同Python3.10の対でNN/hidden/乱数/行動/公開物理軌跡/得点を厳密照合 |
| `diagnose.py` | 発射直前の未観測/未選択/ゲート棄却/指令受理、H4推定役割、喪失時刻区間の事後照合 |
| `verify_job.py` | 全カード・全SHA・制限・前段の検査と完了証拠を保存 |
| `recover.py` / `release_job.py` | `fetch_kernel.py`のGET経路による回収・実コード/CPU/offline照合、合格後だけ後続を解除 |

元NNへ返す観測と行動を保持する。LI1/NR1の**動作候補はまだ作っていない**。
referenceにも照合用の共通NN/物理証拠採取を置き、recordedだけに診断cache/ゲート採取/shadowを追加する。
共通採取を完全な無計測実行と比較する第三の実行は今回含めない。
H4の経由点案もshadowだけ。真の敵役割/射手名/未観測機はshadow入力に含めない。
NR1はmakeObsの既存計算からfloat32代入前のraw値を取り出す。
代替標的のlaunchable照会は元標的が全成立の場合だけ行い、元標的へのAPI呼出しや履歴更新を繰り返さない。
この追加照会の実際の非干渉は、通常/記録対で検証する。

## 固定Phase1と実行順

初回prefix12件＋完走20件、性能標本0。8 Notebookは各4コードセル。
全カードは[campaign.json](campaign.json)に固定し、通常/記録を隣接fresh processで実行する。

| job | 内容 | カード数 | 追加Input |
|---|---|---:|---|
| 01 | L50/BM Redの最初の初回1対 | 2 prefix | 固定runtime226 v1＋新版Dataset v1 |
| 02 / 03 | 残りの初回 | 6 / 4 prefix | 上記＋すべての前段の合格Output |
| 04 | L50/BM Redの最初の完走1対 | 2完走 | 同上 |
| 05 / 06 | 残りの新seed中立性 | 6 / 4完走 | 同上 |
| 07 / 08 | 事前選定済みTIMEUP/護衛喪失ケース | 4 / 4完走 | 同上 |

[最初のNotebook](../../kaggle_nb/notebooks/loss_diagnostics_phase1_j01.ipynb)だけが開始可能。
job02以降は`RECOVERY_GATES={}`のままでは停止する。勝敗を見た枝/seedの変更はしない。
prefixは最初の両陣営行動と1回のenv.stepまで。終了用BaseExceptionで評価器から抜けるため原スコアを作らず、完走へ数えない。
初回prefixで次時刻のmakeObsが発生した場合、その費用も保守的に含む。

固定環境はInput `masahirotatsuta/defence-ai226` v1、Dataset
`masahirotatsuta/asrc-simulator-v110-20261012` v1、事前計画のDocker image、CPU4/Internet Off/Private。
Notebookを起動する外部POST/slug割当/常駐監視は今回行っていない。
開始時には既存運用と同じくInput版/保存image/未使用slugをAPIで確認する。
各jobの保存版は1に固定。起動後にセルを編集した別版へ置き換えない。

## 検査と回収

ローカルで許可されるのは以下のstdlib/ASRCスタブ検査だけ。

```bash
.venv/bin/python experiments/2026-10-15_loss-diagnostics/build_notebooks.py
.venv/bin/python experiments/2026-10-15_loss-diagnostics/verify_local.py
```

全8 Notebookを再生成すると後続解除も空に戻るため、実行開始後は再生成しない。
実行後は実際に割り当てたslugを指定する。回収はGETのみ。失敗版も原本を保存し、合格にはしない。

```bash
.venv/bin/python experiments/2026-10-15_loss-diagnostics/recover.py --job 1 --slug defence-aiXXX
.venv/bin/python experiments/2026-10-15_loss-diagnostics/release_job.py 2
```

`XXX`は起動時に確認する未使用slug。今回未割当。
回収済み原本だけの再検査は`recover.py --job 1 --slug defence-aiXXX --verify-only`。
全前段の実保存4セル、CPU/offline/Private/image/Input参照、原票/worker検査証拠のSHAが揃った場合だけ解除する。
Inputの版は起動前API確認と、実runtime/Agent/配布wheelの固定SHAで照合する。
Kaggle上の原票/幾何再検査は固定worker Python3.10、Mac側は保存証拠/ファイルSHAの確認である。

## 制限と未確認事項

- 公式3秒/7.5 GiBを維持。初回モデル構築を含むチームPolicy時間に、フック設置・Policy構築・native makeObs/deploy/control全体・初期真値保存・gzip処理を保守的に加算して別検査する。元の環境生成/物理積分時間はPolicy時間へ混ぜない。
- 1戦1800秒、1 Notebook4時間、最初の起動からPhase1全体24時間。1対を完了・検査できない残予算では未開始のまま停止。今回は直列、計画上限2並列を越えない。
- 総出力2 GiB、空き10 GiBを確保。runtimeや作業用重みを各Outputへ複製しない。native真値traceは1戦128 MiB上限。上限超過/欠損/NaN/不一致を捨てて成功にしない。
- 無効スロットの正規の`-inf`を許容し、有効logit/hiddenのNaN/+inf等は保存して停止する。
- **C++内部乱数状態の直接取得は未実装**。Python/NumPy/torchの状態、シミュレータ固定seed、初期設定、全サンプルの公開物理軌跡/イベントを照合する。全内部状態の一致とは呼ばない。manager全体のシリアライズは管理状態を変更するコードがあるため使用しない。
- native座標変換の結果ベクトルを記録し、同じPython3.10で侵入幾何/担当/角順位を再計算する。保存ベクトルから独立にnative CRS変換全体を再実行する検査ではない。
- **実際の初回3秒、20完走の中立性、LI1/NR1支持は未確認**。全固定診断と中立性が揃うまで後続の動作/性能試験は開始しない。

検証済み範囲は[verification.json](verification.json)、実装結果は[result.md](result.md)。
