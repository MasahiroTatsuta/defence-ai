# 射程候補と無損失記録の実装・初回CPU検証

2026-10-23、変更前8a6510c4。設計のRルートだけを接続し、先行比較F→Rcapの2戦と、先行全API回収後のRcap通常→詳細2戦を実施する。seed26400000/B26/Red固定。計4戦は14診断のうち先行4戦で、残10戦と性能520戦は後段に保持する。学習/GPU/公式投稿/正式採用は今回行わない。

Rcapは元の固定R0 e30/update13855の重みとNN・観測・報酬・操舵ロジックを保持し、6要素の射撃閾値テーブル最後だけ0.5→1.0へ変更。実際に読むagent_config.jsonと同内容のconfig.jsonを更新した。旧checkpoint証明書は重みの来歴として保持し、変更後設定の訓練済み証明へ書き換えない。

実験ZIP `learnerr0_rcap1p0_e30_20261023_experimental.zip` は13flat/4,538,975bytes、SHA `62d55f46f3ffe59fd009f420c0191782d0bcdaf025d84b5039b08921e6311b7a`。submissionsとDesktopが一致。現行ready ZIPはそのまま保持する。KaggleではInput226/270/294/295の固定C0参照・R0重み・B26重みから同一ZIPヘッダ/全memberを再現し、**候補実ZIPを展開したパッケージ**でcold対戦する。実際に呼ばれたgetUserAgentModelConfigの返却設定も別記録し、返すオブジェクトを置き換えず追加forwardはしない。

エピソード中の記録は元のgzip1のまま。全対戦とnative原票検査が終わってから、新しい記録だけをgzip9へ変換する。各JSONLの全byte/行数/SHAを前後で一致確認し、変換後にも原票検査結果が同一であることを要求。保存版inventoryはその後に固定する。過去の回収原本やinventory確定済みディレクトリを変換しない。

軽量15項目が合格。候補の意味差分・元ZIPの完全再現・実設定関数の非変更・全byte無損失・既存原本変換拒否・改ざん/欠損拒否・cold/NN/同CPU・許可外設定変更拒否・保存4セル/全embedded SHA・再試行フォルダ保持・ローカルML import0を検査した。これはnative完走保証ではなく、完了は新completion.jsonで確定する。

CPU4/private/InternetOff/固定image/配布v1.1.0/3秒/7.5GiB/warmupなしを保持する。4hのUTC期限はstage_clock.jsonで一度固定し、修正・再試行で延長しない。初回34MiB＋中立性50MiBの全原本lease、残10診断66MiB、全520戦の既存×1.5予測、再試行128MiB、将来実ZIP検査128MiBと候補2コピー・全既保持を事前計上して5GiB以内を要求する。空き12GiB、最大5枠/通常1本・無応答再試行時自2本を守る。

30/60秒の低負荷監視と保存SSE、300秒新進捗なしの同条件再POST、全終端・失敗原本・POST lock・API全出力回収を同セッションで継続。モデルへ渡す情報は完了・新エラー・対応が必要な状態変化に絞る。初回の勝敗は診断用で、平均スコア差や採否へ加算しない。実機の配置・RNG・NN・閾値の発現、圧縮後容量・cold/RSSの検証はこれから。

[候補静的票](package.json) / [許可4カードと条件](implementation/plan.json) / [軽量検査](verification.json) / [実行状態](state.json)
