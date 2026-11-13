# D1 native計測

正本はplan.json / source_manifest.json / seed_binding.json / budget.json。
R0・相手・native wheelを固定し、正規共有観測のMWSキー欠測と射撃ゲートを計測する。
Source公開→先頭B26赤の通常/計測2戦全回収・独立検査→資源1.5倍再予測→B26青/A25赤青の残6戦。
GPU0、CPU最大3新枠（旧494/495に2枠予約）、旧全体期限を保持。

元deployは可逆ASTで計測を追加し、元配布の射撃384条件で状態更新/短絡評価/Accessor順序回数が一致。
個々の保存入力は両チーム・NN・hidden・全Python/numpy/torch RNGを通常/計測で厳密再生する。
IRSTのプロセス間順序変動があるため、別native実行の終局点一致は中立性ゲートにしない。
Agent合法観測/指令と外部CallbackのShot/Hitを別streamへ保存し、外部情報を判断へ戻さない。

監視はcontrol.pyとSSE followerの低負荷scriptのみ。新エラー・全完了以外でモデルを定期起動しない。
全回収とnative_completion.json前は成功と扱わない。競技投稿や学習はこの工程にない。
