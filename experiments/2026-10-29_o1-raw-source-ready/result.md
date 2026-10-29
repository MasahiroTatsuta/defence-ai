# O1_raw 新Source接続・native固定batch疎通の準備

日本語で記録する。今回の範囲は新しいSource候補と検査口の準備まで。Kaggle公開/POST/対戦/学習は行っていない。13時間案は未承認で、既存8時間上限とSTOPを保持する。

## 新Source

検証済みSource106のZIPを全SHA照合して別archive `bundles/o1_raw_learning_sources.zip` を生成。115ファイルで、旧94ファイルはbyte不変。原版train、実HandyRL train/ReplayBuffer/Generator、training_adapter、モデル設定とAgent本体は不変。旧Source/原票/重み/提出ZIPを変更しない。候補修正前の版はrevisionsへ残し、上書きしない。

- Generatorの計測後に `src.terminal_teacher_raw.connect` を接続し、Ctrain/O1_rawを明示する。二重installは同契約だけ許し、旧契約のinstall済み状態は拒否する。
- replayに入った教師値を新schemaと照合し、旧schemaや不一致は元replay処理の呼出し前に拒否する。最初16本の監査行にもteacher契約を保存する。
- 新CPU得点/資源/統計検査moduleをprojectへ同梱する。得点/資源だけのscore_rowはverified=Falseのままで、完全なstream/NN/初期物理・RNG監査を省略して受理しない。CPU全工程ランチャーの公開版接続は今回実行していない。
- Ctrain/O1_rawの設定差は保存先だけ。中央訓練seedとreplay seedは未割当placeholderとし、旧使用済み値を自動再使用しない。
- 起動拒否付きの保存4セルpreview `smoke_preview.ipynb` を作成。previewの最初に準備専用guard、Sourceの実行口にもnative拒否guardを置く。予算承認・seed監査・新Source昇格・live起動器の整備前に本番として起動しない。

## 実固定batchドライバーの変更

元Trainerが保存する実sampled batchの原版/Ctrain一致検査を保持した。実4episodeのreplayから終局windowと前16/後56padding windowを作り、元moment・観測・行動・hidden・密報酬を変えず、outcomeと終局paddingだけを差し替える。

通常の実終局/実paddingの2条件に加え、次の人工境界を各terminal/paddingへ投入する。人工教師は実際の対戦結果として扱わず、元probeのdigest、人工probe、人工probe digest、新teacher receipt、synthetic_teacher_only=true / actual_game_score=falseを保存する。新nativeゲートは人工probeと教師票を独立に再計算する。

1. 勝者多重Hitにより、対象playerのU>1
2. 相手の多重Hitにより、対象playerのU<-1
3. loser側だけHit>Shot
4. 発射ゼロの公式分岐
5. TIMEUPの0教師値

12種類のwindowそれぞれで、原版/Ctrainの全損失・勾配・clip・Adam・RNG一致、candidateのreturn系の目標/損失/勾配不変とactor係数1を要求する。人工境界ではvalueのcritic/actor両勾配が非ゼロであることも要求する。各更新結果は315tensorのCPUモデルへstrict再ロードする実検査口を追加した。

さらにNaN・Inf・float32目標は有限でも二乗損失がoverflowする1e20を人工投入し、数値検査による拒否を必須にした。任意の例外を成功扱いせず、所定のnonfinite診断での拒否だけを受理する。この診断更新・人工windowは実学習の32更新や実完走試合数へ加算しない。

新schema `o1-raw-fixed-batch-v1` は上記の検査が一つでも欠ける票、旧schema、native=false、欠けた境界/前後padding/人工教師票を拒否する。旧O1の疎通完了票からraw本学習への流用も拒否し、同じSource archive SHA、新teacher契約、両群の新固定batch票、各4実完走/32実更新/正常終了、API原票/native検証SHAを要求する。

## 軽量検証

新8＋既存33＝**41テスト合格**。以下は標準ライブラリまたはスタブでの検査であり、実TorchのGPU実行結果ではない。

- archive CRC/全member SHAとPython3.10構文。主要凍結ソースのbyte一致。
- 実SourceフックをスタブGeneratorへinstallし、元Generatorが一度だけ実行され、raw教師票とreplay監査が接続されることを確認。旧票/二値群名の混同・旧install済み契約を拒否。
- 人工教師を新契約で再計算し正負の範囲外値/時間切れ等を確認。元probe不変。
- 実Sourceのpadding検査関数へ±2.2を含む配列を与え、後paddingのclipと実momentの改変が拒否されることを確認。
- 旧固定batch票、native未実行票、フラグ不足、境界不足、改ざん人工教師票を拒否。
- 旧O1のmain解放票、異Source SHA、片側3完走の解放票を拒否。
- 4セルpreviewが環境構築・native処理に入る前に起動拒否することを確認。
- 旧契約の境界回帰、保存済み115probe、既存native CPU10条件の再計算も再実行して合格。ローカルtorch/numpy/Ray/ASRC import・起動0。

## 未確認・再開条件

**実GPUでの損失・全勾配・clip・Adam・CPU strictロードは未実行。** Sourceへ実検査口をつないだ段階であり、疎通合格・学習改善を主張しない。115-file archiveは未公開、実seed未割当、launch_ready=false。

新しい境界matrixで計測量が増えるため、固定batch subprocessの上限を各群600秒へした準備候補。previewの3600秒leaseは検討案であり、起動許可ではない。予算承認後の昇格前に、両群・setup/環境検査・全境界・全回収まで入る時間予約を再確認する。足りない場合にケースや32更新/4完走を削って回避しない。

次はGPU全試行予算の承認、新seed全監査とSource/Input/live枠の確認、新Source公開・4セル/全SHA回収、その版に束縛した疎通の順。全API回収と独立検査後にだけ本学習へ進める。監視時はスクリプトのイベント待ちのみとし、定期的なモデル呼出しは行わない。
