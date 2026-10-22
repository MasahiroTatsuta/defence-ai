# 固定R0・8戦の詳細計測と中立性検査の実装

2026-10-22。変更前は`14719476`。公開敗戦診断で固定した4条件を変えず、通常/詳細の4対8戦を実装した。**ローカルの軽量検査までであり、Kaggle接続・実対戦・8戦の中立性認定はまだ行っていない。** Agent、重み、提出ZIP、報酬、性能採否、公開選択は変更していない。

| 対 | 相手 | R0陣営 | seed | 元のカード |
|---|---|---|---:|---|
| 1 | H4 | 赤 | 26110146 | primary_26110146_H4_Red_R0 |
| 2 | C0 | 青 | 26110140 | primary_26110140_C0_Blue_R0 |
| 3 | A25 | 赤 | 26110141 | extra_26110141_A25_Red_R0 |
| 4 | B26 | 青 | 26110140 | extra_26110140_B26_Blue_R0 |

各対は同じ新CPUで通常→詳細をfresh processで実行する。最初1対のAPI全回収・保存版照合・独立再検査を通すまで、残3対を拒否する。これは既存敗戦から選んだ事後診断であり、性能標本へ加算しない。同じseedが相手間で重なることも保持する。

## 計測する情報

[mission_hooks.py](mission_hooks.py)は既存NativeHooksのNN/行動/乱数/制御出力記録を引き継ぎ、詳細側の注目R0だけに以下を足す。

- 実観測の型/shape/bytes、有効mask、実観測航跡の順序/ID/位置/速度/座標系、共有味方状態と収集済みMWS航跡。
- 実forwardの入力・hidden・出力の型/bytesと前後の公開RNG。追加forward、再推論、入力書換えはしない。
- 元NNの標的指令と、実際に評価された発射可否・同時発射数・射程・間隔。短絡評価で通らなかったゲートは「未評価」で保持する。
- 自然に更新された射撃履歴、前回行動観測、実制御コマンド。元のAPI呼出しをラップして結果を記録し、代替標的へ追加の発射可否照会はしない。

LI1/NR1の提案・代替照会・行動介入は呼ばない。標的の真の役割や物理真値をフックへ渡さない。MWSはセンサーのTrack2Dを保存し、敵ミサイルの真の距離を補わない。NN入力の意味は実ZIPの設定・argsと観測生成関数から保存した[observation_schema.json](observation_schema.json)へ結び付ける。

[mission_truth.py](mission_truth.py)は判断側から独立して、元のShotイベントを無変更保存し、別streamへ環境stepのaction_timeを添える。射撃指令成立と実発射を混同せず、missile ID/射手/発射時標的と、そのstepの実指令を照合できる。イベント時刻の近さだけで対応を推測しない。

通常/詳細ともに、元の共通記録に加えて、環境から返った報酬/終了フラグとPolicyへ渡された報酬のハッシュを記録する。詳細の項目別報酬を再実装・再計算する変更ではない。

## 検査の境界

[verify_neutrality.py](verify_neutrality.py)は標準ライブラリで保存原票を検査する。

- 指定R0と相手の全package member、同CPU/実行環境/公開RNG/cold各1回、3秒・初回factory込み3秒/RSS7.5GiB/CPU4を検査。
- gzip展開後SHA/行数/bytes、共通NN/hidden/行動、返却・消費報酬、物理、Shot/Hit/Crash、Shotとstepの対応、終局を通常/詳細で厳密比較。NN/挙動の許容誤差は0。
- 詳細の全NN出力と全deployを共通原票へ結び、短絡評価と元の履歴更新を再生。発射指令を実control、実Shotへ結ぶ。指令成立だけでShotありとは数えない。
- 回収後にだけ真の役割を照合し、敵護衛と致命弾発射機の初航跡/NN枠入り/初選択/初発射指令/実発射の時刻を集計する。見えたことを迎撃可能の証明にしない。

元の試合との勝敗・score・残存・護衛被弾時刻は別欄で報告する。`original_loss_outcome_repeated`は同じく敗戦したという意味だけで、元の軌跡の完全再現ではない。別CPUで元敗戦が再現しなくても、seed/CPUを選び直さず、通常/詳細の中立性と区別する。C++内部RNGは直接保存していない。

## 準備と段階実行

`python3 -B experiments/2026-10-22_r0-detail-neutrality/prepare.py`で、凍結済み840戦の原本/42helperと実R0 ZIPをSHA照合し、[plan.json](plan.json)・[binding.json](binding.json)・[build_manifest.json](build_manifest.json)とgitignore対象の`build/runtime/`を生成する。元42helperは変更しない。workerだけ、専用フックのimport・ML import前のbinding検査・詳細モード切替・step文脈/返却報酬記録の5箇所を生成時に限定変更する。元ソースが違えば生成を拒否する。

R0 ZIP SHAは`62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、重みは`c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14`。13memberを従来のCPU投影と一致させる。モデルはローカルで読まない。

Kaggleの復元済みCPU環境で使う入口は次のとおり。**このコマンドは今回実行していない。** 配置する実装一式にはbuild_manifestが列挙する全ファイルとmanifest自身を含める。

```bash
/tmp/venv310/bin/python -B experiments/2026-10-22_r0-detail-neutrality/run.py \
  --base-repo /tmp/verified_eval --out /kaggle/working/mission_first \
  --stage first_pair --allocation /tmp/live_first_allocation.json
```

`remaining`は`--first-recovery`が必須。回収票のrole=`mission_first_pair_recovery`、status=`api_and_all_files_verified`、plan/build SHA、raw inventoryと全実ファイル、保存版監査ファイルSHAとkernel/version/CPU/offline照合を要求し、最初1対の中立性も再実行する。`passed=true`だけでは解放しない。回収票・保存版監査は次工程で既存fetch_kernel/API回収器へ接続する。現時点で実票はなく、後続は閉じている。

回収済みの一対は、`verify_neutrality.py --baseline <通常原票dir> --detail <詳細原票dir> --out <原票外の新規JSON>`でも再検査できる。原票内へのレポート書込みや既存レポートの上書きは拒否する。

## 資源・残る実測

1戦外側1800秒、段階4時間以内、cold/warmupなし。1戦圧縮128MiB/非圧縮2GiBを上限とし、両者を混同しない。初回2戦はAPI余白込み257MiB、残6戦は769MiB。接続時に既保持2,591,636,978 bytes以上の原本、他の稼働/未開始予約、同段階1回分以上の再アップロード余白を5GiB内へ予約する。初回票は後続6戦の予約も要求する。liveな予約票と元期限がなければrunは開始しない。空き12GiBを要求する。

これらは上限設定であり、詳細計測の実時間/容量・初回3秒・実中立性が収まることは未確認。Kaggle実image/Input版（R0、C0、A25/B26、現行配布）、native wheel/依存、saved code、回収器、30～60秒の低負荷監視・保存版ログから300秒無応答時の同条件再アップロードを、起動前に接続・確認する必要がある。保存版の全回収までを含む起動は今回行っていない。

## ローカル検証

`test_detail.py`の9群が合格。実ZIPの射撃ASTを使った10条件で、元処理と計測処理のnative照会回数・射撃履歴・前回行動・指令・標的が一致した。標的0/航跡なし/発射不可/同時発射上限/射程外/間隔未達/成立/境界を含む。未評価をfalseへ変える改変、履歴改変、乱数不一致、制限超過、切れたgzip、旧build/原票不一致・保存版票改変、予約不足を拒否した。

fixture/stubで検査器の正常/異常経路とShot文脈保存も確認。これは実CPUの中立性や提出互換性の保証ではない。[軽量検査票](local_verification.json)。実ASRC/torch/NumPy/Ray import、モデル読込み、API/POST、実対戦、学習は0。Kaggle8戦の完了票は未作成。
