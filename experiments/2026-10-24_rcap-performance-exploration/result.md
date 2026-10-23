# 固定Rcap探索の段階実行と選択ZIPまでの継続

ユーザーの就寝中ZIPまで継続指示により実装。変更前eb65bdf1、全14診断は受理済み。候補ZIP/元R0重み・NN・観測・報酬・操舵を固定する。追加学習を射程の単一因子比較へ混ぜない。

事前登録の探索160カードを同一ID/seed/陣営/相手/実行順のまま接続。保護H4/C0/A25/BM×赤青8条件の先頭seed16カードを資源pilotとして分離し、初回1組全回収後に残7組を最大2本で実行する。pilotは追加試合ではなく、後で保護80へ含める固定カード。相手ごとの元job順序を保つため探索23job＋独立追試33job＝全56job（元49から+7）。準備時のjob数assertで22→23を訂正し、カード変更やPOSTはその時点で行っていない。

pilot原票/全資源ゲート後にB26主80（初回2全回収後に残78）。元specのfixed-N main pass then guard passに従い、主80不通過は未開始の保護64/追試360を停止する。主通過時だけ保護残64を実行し、固定80完備時に保護ゲート。両方通過時だけ別48hステージで独立360へ進む。候補通過後も実ZIP CPU/offline7戦が必要。不採用なら実証済み固定R0のZIPを出力し、未確認候補へ旧保証を移さない。

相手別のconfig/module/NN健全性契約を実装。H4/BMは配布source SHAを確認し元の設定関数を使い、実ZIPのfocalとFrozen相手のみgetUserAgentModelConfig probe/37logits/512hiddenを要求する。Policy/NNに追加forwardはない。親wallは各試合終了後だけ保存し、全試合終了後だけ新記録をgzip9へ無損失変換する。

Notebook埋込sourceもJSON+gzip9+base64で可逆保持し、展開後全コードSHAを検査。native側では読みやすい原文コード/設定と全API原本を回収する。保存Notebook・POST/SSE/preflight等の付帯記録も容量へ含め、失敗前のgzip1原本も回収できるaggregate圧縮出力capと動的再試行予約を使う。source/設定/外部セル元もSHA固定。

全既保持・全探索未開始・360追試・最終ZIP128MiB・再試行128MiB・新固定票余白込み5,212,797,688bytes＝4.85480GiB/5GiB。通常本比較最大5本・pilot2本、global5枠。新探索期限は2026-10-24T17:08:06.493388+00:00、24hを修正/再試行で延長しない。3秒/7.5GiB/CPU4/offline/cold/warmupなし・外側1800秒、Kaggle8h上限を保持する。

相手別synthetic/固定160一致/部分guard拒否/0SE採用拒否/可逆source/全未来・失敗cap/改ざん拒否など10軽量検査合格。native実測の保証ではなく、完了は全原票と新completion.jsonで確定する。30/60秒監視/SSE/300秒新応答なし同条件再POST・全旧版終端回収を同セッションで継続し、モデルへ渡す内容は完了/新エラー/対応状態に限定する。

[固定カード・条件](implementation/plan.json) / [全資源予約](initial_resource_data.json) / [軽量検査](verification.json) / [実行計画](PLAN.md)。Kaggle POSTと実開始・採否・選択ZIPは未確定。
