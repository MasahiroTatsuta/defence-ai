# 就寝中のR探索→採否ゲート→ZIP

ユーザー追加許可は `../2026-10-24_rcap-rest-cpu/overnight_authorization.json`。変更前eb65bdf1。
全14診断は完了、全監視終了。旧原票/重み/ready ZIPは保持。

Rの事前登録520カード・2SE/片側t p<=.025・保護非負/陣営負2SEなしを固定する。
今回のexecutorは探索160のみ（24h）。不通過なら360追試は開始せず、検証済み固定R0のZIPを出力。
探索通過時だけ別ステージ48hで固定360独立追試。同時に全520を解放しない。
Rcap採用候補には実ZIP最終CPU/offline7戦が必要。旧R0の7戦保証を転用しない。
射程比較は重み固定で追加学習を混ぜない。P/GPUも下流全予算不成立のまま起動しない。
公式投稿は実施しない。選択ZIPをsubmissions/Desktopへ同一bytes保存し記録する。

未測定保護条件H4/C0/A25/BM×赤青8組は、元の探索guard先頭seedのF/Rcap16カードを
そのまま資源pilotにする（追加試合ではない）。初回H4赤1組を全API回収後、残7組を最大2本。
全16原票・実資源ゲート後に元のB26探索main80（初回2を全回収後に残り）、続いて残guard64。
元jobのpairを保持してpilotを抜く。元guardは相手ごとの順序で、pilot除外後も7 jobが非空。
探索23job＋追試33job＝全56job（元49から+7）。準備時の群数assertで22の見積もりを訂正した。
各pair内の実行順、seed、陣営、相手、カードID、標本/採否は変更しない。
pilotの好不調を次カード選択に使わない。元comparison_specの
「fixed-N exploration main pass then guard pass; failure stops unstarted stages」に従い、
B26 main80完備時に主ゲートを計算し、不通過なら未開始guard64/独立360を停止する。
先行guard16は資源確認の固定カードとして全原票保持し、部分guardで採否を計算しない。
main通過時だけ残guard64を実行し、guard80完備時に保護ゲート。両方通過時だけ独立追試。

全14で実証したworker/NN/報酬/計測を保持し、相手別のmodule/config証明を接続する。
H4/BMは既存配布sourceのSHAを検査、NNがあるfocalとFrozenL50相手のみ37logits/512hiddenを要求。
getUserAgentModelConfig probeも実ZIPパッケージだけへ適用し、H4/BMは元関数のまま。
各試合終了後だけ親wallを保存、全試合後だけ新記録をgzip9へ全byte無損失変換。
Notebookの埋込sourceはJSON+gzip9+base64で可逆に保持し、展開後全source SHAを検査する。
native側のコード/設定は従来通り読みやすい原文で全回収し、API/POST/SSE等付帯記録も容量へ含める。

既保持基準は更新ゲート2,724,590,765bytes（初回/残10付帯記録と最終票余白込み）。
旧条件最大と観測最大の大きい方×1.5を保持、固定費は全付帯記録最大×1.5＋2MiB。
全160未開始/360将来/最終ZIP128MiB/再試行128MiB/新固定票余白を合わせ5GiB以内。
pilotは少なくとも全回収16MiB/組を確保。job最大12試合、native4hではなくKaggle8h。
通常pilot2本/本比較最大5本、global5枠、300秒新応答なし同条件再POSTと旧版全終端回収。
ログ上限で失敗した試合/途中jobは成功へ加算しない。
precompression失敗原本も回収可能になるよう各jobに全raw失敗capを設定し、
既存workerのcompressed match capで残job容量を実行中も守る（3秒/7.5GiBは変更しない）。
活性normalの上振れと重複/失敗原本を再試行128MiB以上の動的予約へ計上し、枠/容量で再POST不能なら理由と再開先を残す。

実装中。prepare/検査/POST/全回収が完了するまで探索開始/完了を認定しない。
