# A/B実験候補ZIPの実物検査（実行前）

ユーザーの追加指示「最終的に何らかの提出zip作るまでやって」に従い、固定済みA25/B26をそれぞれ実験候補ZIP化した。既存C0からの変更はmodel.pthと対応するcheckpoint.jsonの2ファイルのみ。各13flat、4,539,168 bytes、64,000,000 bytes以下、CRC/内部SHA/AST/JSON/必須4関数/確定GPU証明書/元C011ファイル維持/Desktop同一bytesを確認。

- A: learnera25_20261017_experimental.zip / SHA832a92b4010239c1b0dd1804a83bfc64164627398f570e88849648f45c9132c3
- B: learnerb26_20261017_experimental.zip / SHAae2c118d2cd58852445853df737217a38dcee0a0f56d572827e4641119b32e21

実物ZIPを固定Inputからbyte一致へ再現し、展開してKaggle CPU/Private/InternetOffで各7戦（H4/固定C0/BenchMark赤青＋同型）。A最初1戦の全回収/API/独立監査後だけA6とB1、B1全回収後だけB6。seed26101890/3秒/7.5GiB/CPU4/指定Py3.10と依存を維持。公式応答境界内に全観測費用を含め、初回factoryも当該チームへ一度だけ加算し、resetと次env.stepを重ねて加算しない。315 finite CPU tensors/active37 logits/hidden512/4関数/reset/実Policy由来/初回cold/Scope復元を検査。warmupなし。

軽量8群（stdlib/実AST/stub）のみ合格。実native/モデル読込み0、実ZIP offline未検証・未投稿。270探索/660追試未実施、性能未確定。元274失敗は保持し最終ZIP戦で置換しない。H4/L50の既存2選択は維持する。実行する場合は同セッション連続監視→全出力回収→監査まで継続する。

正本: plan.md/packages.json/campaign.json/build_manifest.json/verification.json、実行後は各jobのexecution.json/recovery_report.json/audit.jsonとwatch_state.json。
