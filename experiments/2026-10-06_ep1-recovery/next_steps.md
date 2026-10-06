# 次の修正・再開条件

回収は完了。元defence-ai124 v1のerror/failed/全原票/POST lockと実行helperを保持する。現在のcampaignはfailed_stopped_new_starts、実行中0。今回の完走通常Aを元campaign合格へ書き換えない。

次は変更前を保存し、別の実行版で以下を修正する。

1. check_nnの「forward後RNG＝行動選択後RNG」を取り除き、実際のisDeterministic=Falseを前提に時点を区別する。NN forward前後、warm入力取得前後、同step内のPolicy間・Policy後→deployの整合を検査する。新しい対の全NN引数/hidden/logits/RNG/actionのbytes完全一致は維持し、samplingの乱数消費を消去・変更しない。
2. equal_fullの生UUID比較を、SHA確認済みのshared_verify.reference_structure/track_structureによる参照共有関係へ置き換える。元4ストリームの正規化内容は全比較し、時間2値以外の数値・fieldを省かない。UUID一文字の違いと、参照関係やラベルが壊れた場合を別の実原票fixtureで検査する。
3. 完走1548推論を使う回帰検査と、samplingでRNGが進むスタブのcheck_nn全体検査を加える。従来のスタブはRNGが一定で、元チェック全体のこの前提を検査できていなかった。ローカル実ML/ASRC/Ray/pickleは禁止を維持する。
4. 修正済み全26 Notebook/回収器/監視器を新しいcampaignとして固定・保存し、最初1対のA_referenceとEP1_readonlyを同じNotebook/CPUで実行する。124の完走Aは出所照合の材料として保持するが、別CPUのreadonlyと組み合わせて「同CPU1対」にしない。新slugを完全な所有一覧で確認してPOST一度、元failedの再送はしない。

読取り8→動作8→未使用20seed160、最初1対先行・最大2系統、異常で新規停止/他系統回収、3秒/7.5 GiB/4vCPU/1800秒/6時間、旧image/Input/元30 helper/Agent/L50/ZIP/EP1規則/統計は維持する。CPU選別の自動再試行・NN許容誤差追加・自動採用を加えない。新しい再開コード・Notebookはまだ作成しておらず、新規実行0。
