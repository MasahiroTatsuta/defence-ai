# 再開と省エネ運用

2026-11-11 JST。基準保存`debc3dd82`以降、rootが以下を実装。新規Kaggle POST/新学習/新実対戦0。
前回の3並行担当は利用制限で停止したため、以後はユーザーの消費抑制指示に従い並列モデルを起動しない。

## 省エネ引き継ぎ（2026-11-11 05:23 JST頃）

実取得で残15%を検知しモデル作業を停止。実装保存コミット`5b1f2398a`、新POST/学習/対戦0。
次resetは2026-11-11 01:02:23 UTC、CLI同threadをgpt-6.1-sol/highで一度再開する設定。
quota watcher PID41102、旧494/495 watcher PID22016（再開時は実process/状態を再確認）。
seed監査は完了しfinisherは正常終了。GPU/nativeは動いていない。
GitHubへ今回の新コミットはまだpushしていない。既存dirty cache3件は保持。
中間ZIPはartifact_manifest.json参照、提出物や学習済み成果とは扱わない。

## 今回保存したもの・すぐ次にすること

- `budget.json`/`protocol.json`/`clock.json`/`authorization.json`: 再配分を作成。旧探索28attempt/4,925ファイル439,076,236bytesを独立SHA再照合、原票は`prior_exploration_inventory.json.gz`。
- `seed_binding.json`: 2,141seed予約済み。初回監査は型説明2件のみ失敗原票保持、`close_seed_audit.py`と`seed_range_supplement.py`が照合を完了。`live/seed_completion.json`はall_seed_audits_passed。これらは**再実行しない**。
- `residual_model.py`: 三成分gate/幅32、base315tensor凍結/eval/no_grad、上限0.5残差、target据置、parentの前回標的slotをcontext内で集約、relative射程の自己/味方集合も対称集約。
- `native_contract.py`: 固定94観測によるゼロNN/hidden/RNG一致、人工1更新、base不変、mask/target/上限/CPUロードの検査。**未実行**。`model_fixture.json.gz`は既存v120 R0から抽出、性能教師ではない。
- `build_bootstrap.py`と`prepared_bootstrap/`: Source531/既存CPU runtime/Inputを使う4セル。CPU契約検査→初期wrapper state→14flatの`SwitchResidual_zero.zip`を生成する仕様。
- `bootstrap_control.py`: CPU起動/同条件300秒新ID/全API回収の実装草案。安全検査票`bootstrap_safety.json`がないので今はPOST不可。
  **最優先はこのcontrollerの未試験部分をレビュー・必要なstubテスト→安全票のSHA固定→初回CPU起動**。
  `post()`の途中エラー/応答不明/旧job監視継続/再回収/自動再開時adoptを特に確認。自動adoptは未実装で、既存attemptがあれば新POSTを拒否する。
  現時点で`bootstrap_runs/`もPOST lockもなし。入力から実R0/Source SHAを照合し、新旧予算/seedを緩めない。
- `local_checks.json`: quota境界9テスト・全Python構文・予算算術・4セル生成のみ。native合格票ではない。
- GPU学習overlay/runner、native12の実対戦比較、探索/追試/ZIP7runnerは未実装。後述の接続方針を使う。
- initializer/replay/optimizerの乱数seedを旧269...へ放置しない。新予約のadapter_initialization=27909000をアルゴリズム乱数へ共用する場合は、その意図を票に追記する。新規seedを勝手に範囲外へ増やさない。

## 使用量の制御

`tools/codex_eco.py`が公式`account/rateLimits/read`でCodex 300分枠を取得する。
実取得2026-11-10 20:03 UTC頃は残97%、次回reset 2026-11-11 01:02:23 UTC。
これはローカルCodex認証での取得結果。モデル使用量の推定値ではない。

- 各まとまった編集・外部起動前に`live/eco/status.json`を読む。180秒より古ければ`probe`を実行。
- 残20%以下は新しいモデル作業を止め、残15%以下は至急引き継ぐ。取得不能でも新しい重い作業を始めない。
- `RESUME.md`へ実状態を更新し、`python3 tools/codex_eco.py checkpoint --config experiments/2026-11-11_context-residual/live/eco/config.json`を実行してターンを終了。
- 実験の監視・SSE・300秒無応答・全回収scriptはそのまま継続。待機のためのモデル呼出しはしない。
- watcherが**サービスから新しい枠を確認**し、残25%以上・checkpoint後120秒・全体期限内なら、同じthread IDをCLIで1度だけ再開する。
  消費抑制のため、次回はローカルモデル一覧で確認した`gpt-6.1-sol/high`を使用する設定（現在の会話モデルは変更していない）。
- checkpointなしに別のモデル作業を起動しない。`--last`や別アカウントを使わない。credit購入/手動reset消費はしない。
- 協調停止方式なので、既に進行中のモデル推論を厳密20%の瞬間で強制停止するものではない。
- 待機ループとRPCはモデル推論0。再開後の実作業は通常どおり使用枠を消費する。
- 起動/プロセス生存と残量取得は実確認するが、resetを跨いだ本番の自動再開は未検証。分岐テストだけで実証済みとはしない。

## 次の実装

1. 【完了】予算再配分票と統計設計を確定。旧探索28attemptの全ファイル439,076,236bytesを独立再計測。
   旧探索988→448MiBの540MiBと、旧未実行追試2222MiBを新台帳上で再配分。旧原本/旧票は無変更。
   新2762MiB = native102/資源84/探索668/独立追試1502/学習256/Source16/metadata32/追加retry102。
   旧実ZIP7の30MiB、ZIP2コピー16MiB、旧128MiB失敗枠/既消費34,905,516bytesを維持。
2. GPU残14980.775秒に対し、smoke2400/main10200（実学習7200＋準備等3000）/検査限定retry1800=14400を予約する案。
   mainを丸ごと再実行できる予備はない。旧jobと新jobのlease両方が入らなければ無応答再POSTしない。
3. 【実装済み・native未確認】`residual_model.py`。ModelBase wrapper、baseは全315tensorを凍結/eval/no_grad、LSTM hidden継承。
   合法観測のparent/commonとmask付きentity集合の平均/最大/件数＋base logits/criticからcontext。
   enemy/IRST順序を新たに識別に使わない（baseのtarget敵slotもcontextでは対称集約）。
   gate3成分/小さなexpert heads、actor末尾ゼロ初期化、delta=0.5*tanh、targetを据置。
   gym空間からturn/pitch/shotInterval/shotThresholdのsliceを取得、-inf/mask維持、死者の勾配なし。
   critic value/returnも小さな0初期残差。adapter構築はfork_rngで既存乱数列を保存、forward追加乱数0。
   train overrideでbase.evalを維持。新checkpointはwrapper全stateをstrict load、base315不変を独立検査。
4. Source497正本`bundles/pmix_sources_input.zip`の既存UPGO/rolloutを別rootへ展開して再利用。
   固定batch検査はtrainableのみautograd、base.grad=Noneと全tensor不変を別監査。旧315/Ctrain/Pmix/10800sのhardcodeは新版検査票で置換し、旧成功を継承したと偽らない。
   報酬・相手Pmix25/25/50・学習率1e-4を維持する案。新v1.2.0学習環境は未検証。
5. native12/初期R0同入力logits-hidden-RNG-action一致→3相手両色を含むGPU疎通→7200秒学習→資源20。
6. 候補1つを探索前に固定し、新探索160（20seed×2相手×両色×2方式）→別45seedの追試360。
   両相手で正2SE・片側Student p<=.025、色別負2SE禁止。候補すり替え/旧標本合算なし。
7. 新版実ZIP7を全回収して、採択ZIP/不採用候補と理由/研究結果/引き継ぎを成果物にする。

全て設計案で、native合格・seed予約・live枠照合・予算発効前にはPOSTしない。
期限2026-11-14 02:57:41.860551 UTC、GPU累計22h/保持16GiB、CPU新3＋旧不明2を保持する。
NR1はnative0/8の未実行枝で、性能不採用と記載しない。現在R0も追加学習候補も状況認識の機能自体は既存。
