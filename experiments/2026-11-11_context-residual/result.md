# 状況依存残差研究の結果

選択は **R0**。v1.2.0の実ZIP7戦に合格し、提出用ZIPをsubmissions/Desktopへ保存した。競技投稿は行っていない。

凍結R0の315テンソルとLSTMを保持し、合法なAgent観測から3成分gateと上限0.5の行動logit残差を学習した。追加学習対象は56,994パラメータ。標的選択は元のR0を維持する。
R0自身も状況依存のNNであり、本研究はその上に小さな補正を追加した単一候補の検証である。

GPU本学習の学習窓は7200秒、完走83試合、保存候補の更新11519回。基準315テンソルの完全不変、実保存バッチの原版loss一致、CPU strict読込み、全相手/seed/教師/replayを検査した。

| CPU段階 | 採用した完走数 |
|---|---:|
| resource | 20 |
| selected_ZIP | 7 |

native12とGPU疎通8試合は実装・互換性の検査。資源20戦は資源予測用で、性能比較へ合算しない。失敗版や旧版標本も合算していない。

資源の1.5倍再予測が通らず、性能比較は起動していない。このため本候補の改善効果は未検証としてR0を選んだ。
{'all20_complete': True, 'case_job_nonmatch_caps': False, 'fixed_host_API_one_MiB': True, 'retention': True, 'absolute_deadline_with_retry_ZIP_queue_reserve': True, 'exploration48h': True, 'confirmation104h': True}

状況別gate配分と補正強度は`switch_diagnostics.csv`へ保存した。元の実観測だけを読み、通常/計測replayの値と乱数不変を照合した。観測フレームは独立な性能標本ではなく、状況との関連から因果関係や攻撃/回避といったexpertの意味を断定しない。

学習時/CPU提出時のcriticキー順の差を検出し、実保存recipeで検証した順序を候補configへ保存した。JSON値の等価性だけではこの差を検出できない。

GPU累計の保守加算は73986.009秒/79200秒、全工程保持予約は17152643825bytes/16GiB。11月14日の元の期限・原本・旧失敗を保持した。

この研究の全原票は1875ファイル/152414007bytesを再SHA照合。旧494/495の受付不明監視はこの完了判定へ含めず継続する。

提出用ZIP SHA256: `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`
