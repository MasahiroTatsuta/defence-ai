**確定終了：主240戦完了・R1不採用（2026-10-21 06:00 JST）**: 302〜322 v1の21job、240完走/実対戦error0、全5786原本428,474,932bytesの全回収・再SHA照合・最終GET合格。R1−R0 −0.35338（−10.31SE）、R1−C0 −0.19859（−8.29SE）で既定ゲート不通過。残1530戦/131jobは未起動で停止。全監視PID終了・実行中/回収待ち0。R0平均0.69333/C0 0.53853/R1 0.33995、R0−C0は探索内+4.57SEで追試候補、採用差替えなし。最終ZIP検査・投稿なし。
[確定結果](../2026-10-21_reward-r1-performance-review/result.md) / [完了票](../2026-10-21_reward-r1-performance-review/completion.json)。以下は実行中・実装の履歴。

**初回3戦を全回収・監査合格（2026-10-21 00:59 JST）**: 302 v1で3完走/error0、121原本4,036,225bytes（inventory自身込み4,061,634bytes、lease8,098,154bytes内）。公式最大0.873000秒、生成＋初回0.904767秒、RSS0.845627GiB。同CPU/初期物理・公開RNG一致、C0参照/no ZIP重複/実保存版全4セル/環境/重み/全SHAを照合。C++内部RNGは未取得。採否は主240戦完備後、3戦の得点で候補選別しない。303 v1で次12戦を開始、最大5並列へ段階進行中。[初回完了票](first_triple_completion.json)。単体native/監査票のperformance_samples_added=0は重複排除前の値であり、性能原票の採用件数はstate.jsonのverified_matchesとgatesの完全行列で管理する。

**2026-10-21 JST実行中**: 初回性能3戦をdefence-ai302 v1/kernel139844903へ1回POSTして受理、保存実4セル/CPU/Private/offline/image/Inputを照合。OUT時刻2026-10-20 15:42:16 UTCから実処理開始、復元・環境確認を経て対戦へ。段階期限は最初の準備開始15:30 UTCからの探索24hを維持。初回全回収合格前に後続は起動しない。

実行中Notebook/重み/seed/42helperは変えず、ローカル状態照会をSDKのuserName/kernelSlugへ修正。旧snake_caseでは302のstatusが404、SDK形式ではrunningを実測。旧SSE/300秒検出プロセスと原ログを保持し新しい状態監視へ引き継ぎ、対戦の再起動0。Input226はSDK形式でもstatus404のためpull v1/image＋現行保存Outputの元bundle_manifest SHA一致で確認、Kaggle側全bundle SHA検査も保持。270はSDK形式でcompleteを確認。404をcompleteへ変換しない。POST前のgit凍結判定は不変4ファイルを対象とし、変動するpreflight原票を含めて停止した誤判定を補正。16回帰合格、ローカルML/Ray0。Downloads A25/B26は直前回収SHAと一致。

以下は接続設計と初期調査の履歴。

# R0/R1性能比較：資源制限・段階ゲートの接続

2026-10-21 JST。ユーザーは「資源制限と段階ゲートの接続・初回3戦の検証＋もう寝るので性能比較1770戦も実施」と指示。全段階の条件を満たす場合に最大1770戦まで実施する。採否条件を満たさない場合は後続を止める。投稿・新学習・候補差替えは含めない。

元カード1770・seed20/50・3者順序・C0/R0/R1重み・40既存計測/Agent helper＋C0参照helperを保持し、runnerの許可入口だけを段階接続。最大12戦×152job、各段階最初3戦の全API回収・実コード/環境/Input/重み/初期状態/RNG/cold制限の独立監査後だけ最大5並列。nativeの初回API待ち解除を自己申告だけで行わず、解除時に監査票・原本inventory SHAをNotebookへ固定する。

全未開始jobを条件別1.25倍のleaseで先に予約し、既19回収アーカイブ/既存ZIP/将来ZIP検査128MiB/再試行128MiBも含め5GiB上限を確認。nativeはAPI用1MiBを差し引いた出力lease、回収後はAPI原本とinventory自身を含むleaseを検査する。10GiB空き、3秒/7.5GiB/CPU4/warmupなし/各1800秒/Notebook8hを保持。探索24h・追試48hはPOST準備時のstage開始からのUTC期限をNotebookにも固定し、待機を含め期限を延ばさない。

主240→追加270→独立追試主600→追加660を段階接続。各主段階/全段階の完全な原票行列を既定compare_scores.pyへ渡し、seed単位SE・R1−R0/R1−C0の主2SE・相手/陣営/保留/BM保護をそのまま適用する。欠損/重複/NaN/SE0を改善確定にせず、不通過なら止める。各段階最初3戦は通信・検査のゲートであり、強さを3戦で判定しない。

300秒無応答では同じカード/重み/限界で別slugへ再アップロードし、旧版も終端・全回収まで監視。重複試行の採用は得点を見ず、POST順で最初の全検査合格を選び、前の試行が生きていれば選択を待つ。全重複原本を資源計数し、ゲート不通過や制限を再試行で隠さない。

軽量16件合格（全1770一致、未解除/不正カード/上限拒否、全件予約・重複原本、段階欠損/不通過拒否、採否の欠損/重複/NaN/SE0、実4セル・共通期限・実準備文で3依存先とC0全SHA、Mac native拒否、重複先行待ち、採否不通過時POST禁止、owner APIの空slug/404と通信失敗の区別回帰）。ローカルML/Ray0。読み取り疎通でowner一覧のslug空欄を発見、refからslugを得る修正を行い回帰追加。修正前POST0。

低負荷30秒GET/SSE/300秒無応答検出/caffeinate、モデルには初回3戦合格・段階判定・新エラー・完了を中心に渡す。スクリプト自動進行とCodex自身の原因調査/修正を区別する。実状態は[state.json](state.json)、各runs/*/watch_state.json、job01/recovery_report.json、gates/*.jsonが正本。起動時刻・実開始はSSE OUT時刻で区別する。

直前の資源見積り：[CPU12確定結果](../2026-10-20_reward-r1-cpu12-review/result.md)。全段階通過時の試算は1.25倍で探索14.71h＋追試33.43h、4.848GiB。完走保証ではなく、時間/容量/採否境界は緩めない。

実行枠の初回照会は並列でAPI429となったため、既確認の終端版を版/実行時刻キーで保存し、未確認版だけ1.1秒以上間隔の直列照会へ修正。429で残り照会を打ち切る回帰を追加、条件/枠上限は保持。修正前POST0。

Input226はpullでv1/固定imageが得られる一方、現行セッションstatusは404。completeとは扱わず、現行Output一覧からbundle_manifest原本を取得して元の固定SHAと照合する入口を追加。Kaggle側でも元の全bundle SHA検査を継続する。別Inputの404/manifest欠損・SHA不一致は拒否する回帰を追加。Input/評価条件変更・この修正前POST0。
