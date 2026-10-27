# 共通Input保存・得点計測接続・中立性検査の実装（2026-10-27）

**実装と軽量検査37件は合格。Kaggleでの実中立性診断・Input公開・追加学習は未実施。**
共通コードの重複を省く方式は実装したが、旧2者520戦の保守proxyでも5.05740GiBで5GiBを超える。
新しいGPU学習・3者比較等も未計上なので、native/学習の起動条件は未成立。
旧原本の削除・置換、旧case/fixed上界や評価制限の引下げ、seed予約は行っていない。

## 保存方式

- [shared_source.py](../../kaggle_nb/shared_source.py): 明示した共通ソースを決定的ZIPへ1回だけ保存し、Inputのarchive SHA/bytes・manifest SHA・全member SHA/bytesを検証。
  freshな一時ディレクトリへ展開し、Outputへは参照票だけを保存する。Input archiveはローカルでも保持する。
- [source_reference_notebook.py](../../kaggle_nb/source_reference_notebook.py): 旧4セルNotebookを読取り、helper埋込みとOutputへのコピーだけをInput参照へ変更する。
  JOB/ALLOCATION/SPEC/GATES・後続3セルを維持。bootstrap検査時間も開始時計へ含める。
  元Notebookは変更せず、未知の構造は推測変換しない。Input欠損時の旧版へのfallbackはしない。
- ZIP traversal/重複member/リンク/余分なソース/既存展開先への上書きを拒否。
  SHA検証を通った全memberを再展開できるため、ソースの省略ではなく保存場所の共有である。
  本番の旧回収器に無条件で流し込まず、新しい参照契約の検査を使用する。

旧D1 canonical保存Notebook9本を、元inventoryのSHAへ照合して変換した。
共通104ファイルは合計696,757bytes。計測関連6ファイルも加えた共通110ファイルの最新archiveは254,033bytes。
Notebook入力本体は約254KBから約50KBになる。旧版の実行出力を削った分は削減量へ加えていない。
参照票に4KiBのパス余白を加え、各jobの削減は最低882,516bytesと計算した。

| 旧2者520戦＋資源診断の43jobひな型での試算 | bytes |
|---|---:|
| 直前proxy | 5,468,032,629 |
| 共通Input参照を当てはめた参考値 | 5,430,338,474 |
| 5GiB上限超過 | **61,629,354** |

これは**説明用の反実仮想proxyであり、新しいlease/起動許可ではない**。
新しいGPU学習・3者化・計測診断・今回を含む最近の付帯記録や保存版失敗時の増分を含んでいない。
参照方式のnative実回収を測って固定費の上界を再検証する必要もあり、現在はNO-GO。
不足はこの約62MBだけとは扱わない。旧原本の間引き、失敗試合除外による成功扱い、旧安全係数の切下げで合わせない。

[容量レビュー](storage_review.json) / [共通Input参照](source_bundle_reference.json) / [原本・実装のSHA記録](source_manifest.json)

生成したarchiveと過去条件のNotebook previewはローカルに保持し、Gitでは生成物として除外する。
previewのInput先`UNASSIGNED_SOURCE_INPUT`は未割当。過去の期限・カードを保持した変換確認用で、新規実行用Notebookではない。

## 学習環境への計測接続

- [terminal_score_probe.py](../../src/terminal_score_probe.py)はreset後に全10Fighterの初期弾数とHit callbackを設定し、終局残弾・実sim秒・終了理由・勝者を読み取る。
  護衛/死亡機を除外しない。Fighter集合欠損・途中試合・エラー・不正な計数は拒否する。
  元のoutcome/manager scoreをそのまま返し、公式S/Uとplayer対応は別の計測票へ保存する。新しいUをreplayへ渡さない。
- [計測専用Environment](../../simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/envs/ASRC/ASRCAISim1ScoreProbe.py)を新設。
  旧Environment本体は変更せず、完全修飾env名と`terminal_score_probe=true`を明示した時だけ接続する。
- [score_probe_connection.py](../../kaggle_nb/score_probe_connection.py)が、旧envのSHAとInputソースを検査して/tmp repoへ新モジュールを設置する。
  `MeasuredGenerator`は選択したworkerの既存Generator.executeを1回だけ呼び、返るepisodeを変更せず、別の計測票を保存する。
  旧Generatorクラスや他workerをmonkeypatchしない。workerごとに別の保存先を渡す契約。
- 計測票が未保存のまま次episodeへresetすることを拒否し、上書きもしない。
  追加forward/抽選は0。全0報酬でGeneratorの`np.sum`が返すnumpy scalarも、元episodeを書き換えずにJSON保存する。

接続の順序は、Input検証・展開→`prepare_overlay`→返るprojectパスをworkerのPYTHONPATHへ追加→新envを`make_env`で選択→生成したGeneratorを`MeasuredGenerator`で包む、となる。
新envは元クラスを継承するため、既存pool seed hookは元クラスへ適用する。どちらかのseed条件を緩めて合わせない。

配布v1.1.0の`SimulationManager::reset`がevent handlerをclearすることは配布C++ソースで確認した。
複数resetでcallbackを重複登録しないfixtureも通過したが、**実wheel上の複数episodeは未確認**。

## 中立性・回収の検査

[check_terminal_score_neutrality.py](../../kaggle_nb/check_terminal_score_neutrality.py)に次を実装した。

1. `write_case_manifest`: workerの閉じたstreamを参照し、旧episodeの教師値/報酬・終局・資源・Input参照の証拠票を作る。
   native区分は実行場所から決める。Mac等では明示したstubモード以外で作成しない。
2. `check_pair`: NN入力/出力/hidden/行動/報酬/公開RNGを含むcommon、全物理、Shot/Hitの各streamを解凍後bytesで0許容照合する。
   さらに物理ログの初期/終局残弾とイベント側のShot/Hitから公式得点を独立再計算する。
   同じ欠損ログを両群へ入れても、計測票との独立計数照合で拒否する。
3. `check_recovered_pair`: fetch後の全inventory SHA/bytes・ファイル集合・正常終端・実4セル・保存版/CPU/private/offline/Input metadataを検査してから対を照合する。
   外側で固定したinventory/セルSHAとmetadataを必須入力とし、旧保存版や別Inputへ推測で置き換えない。API呼出しはこの関数自身では行わない。

CPU4/公式応答3秒未満/Policy生成＋初回3秒未満/RSS7.5GiB未満/warmupなしを保持。
NaN・NN証拠欠損・hidden変更・報酬変更・原票改変・実行中保存版・未完了票は失敗とする。
`native_required=True`が既定で、stubの結果は`passed_stub_only`まで。C++内部RNGは未捕捉のまま明記する。

## 検証範囲と未確認事項

Python3.10.13の軽量37件（新規21＋旧得点/移行16）が合格。旧配布得点分岐の3,564条件も維持。
スタブの返却メソッドは実GPU294の凍結EnvironmentからASTで取り出したoutcome/score/terminal/players/rewardを使った。
仮の推論16回/hidden/行動/公開乱数/物理/旧episodeの一致を確認し、元クラスが変更されていないことも確認した。
**これは実NN forward、実Ray、実ASRC、native中立性、提出互換性、性能改善の検証ではない。**

Kaggle版のInput検証・新保存方式での全回収、実10Fighter/Hit計数、固定重みの通常対計測、実資源/初回時間は未確認。
さらに固定重みで一致しても、非同期学習では追加の保存時間が生成速度・受信順・モデル世代へ影響し得る。
GPU疎通では別に確認し、O1を比較する時は旧教師値の対照Ctrainにも同じ計測を接続して条件を揃える。
今回O1/Pmix/NR1や報酬/optimizer/学習相手の変更は行っていない。

起動前checkpointは`6149023a`。旧Environment/Generator/train/Fight/採点部とR0 ZIPのSHAは不変。
新規対戦/学習/POST/seed予約/Input upload/ZIP提出は0。Kaggle監視プロセスも今回は発生していない。
今後起動する際は省エネの状態変化通知・300秒実応答なし同条件再POST・旧版を含む終端/全回収を継承する。

```bash
.venv/bin/python experiments/2026-10-27_source-reference-score-probe/check.py
```

[検査ログ](checks.json) / [固定入力](inputs.json) / [最新の保存方式検査原本](check_runs/run006/storage_review.json)

次は全保持量を再計数し、さらに無損失で削減できる共通設定/保存形式を検討して、GPU・3者評価・失敗再試行・最終ZIPまで含めた新しい予算を確定する。
その後にだけ、未使用seedを監査して固定重みの最初の通常/計測1対を準備し、完走・全回収・検査を経て後続を解放する。
