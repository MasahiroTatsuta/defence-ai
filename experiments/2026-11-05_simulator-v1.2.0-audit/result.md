# 配布v1.2.0の回収・差分と今後の課題

**同日追加：専用CPUの実測が完了。** 診断7戦（R0 ZIP4・基準3）とnative影響診断を全回収・独立検査した。新版性能は未確定、共有環境は従来のまま。[実測結果・更新された残課題](../2026-11-05_v120-cpu-impact/result.md)。以下は回収・静的監査時点の記録。

Downloadsのsimulator_dist_v120.zipを、配布READMEの表記 **1.2.0** と確認し、zip_data/simulator_dist_v1.2.0.zipへ無変更保存した。188,008,972bytes、SHA256は5dbb73bb23f0e54cb33da6b42d5986ce13f72b64c60dc913581b1e9b18fff4bc。これは回収と静的監査であり、現在の作業環境・Kaggle Dataset・Source・実行中CPU比較はv1.1.0のまま。

## 確認した変更

旧配布ZIPそのものと新版ZIPの全7,187ファイルを比較し、同一7,173・変更14・追加0・削除0。変更はREADME、C++ソース7個、3プラットフォームのwheel各2個、計6個。旧新版全CRC/SHAと変更wheel内のRECORDを独立再検査して合格した。

| 変更 | 実装と当プロジェクトへの影響 | 今後の優先度 |
|---|---|---|
| オープン部門の降下旋回の左右差修正 | R8ContestMassPointFighterのfromDirAndVel/dstDirで、+90度を超えるrollの折り返しをM_PI-rollからroll-M_PIへ修正。READMEは旧版で右降下旋回がほぼ水平だったと説明。R0/Ctrain/Pmixは全て同じ制御モード・dstDirを使い、pitchTableに降下側を含むため直接関係する。実際の操舵頻度や勝敗への影響量は未測定。 | 高：固定重みの新版再評価を必須とする |
| IRST航跡の順序変更 | IRSTV2が匿名UUIDでsortするようになった。READMEは探知ごとにランダムとなり、同じseedでも実行ごとに順序が変わると説明。当方の3候補は観測角度で再sortしており、元順序によるID照合は見つからない。ただし同角度のtie・上限20件への切詰め・hidden状態への影響まで0とは言えない。 | 高：順序感度・同seed反復・比較の再現性を確認 |
| Agentからの座標系経由の観測外情報取得を制限 | Agent accessorのgetCRSes/getCRSを例外にし、Agent/Controller/PhysicalAssetからのCoordinateReferenceSystem生成経路も制限。実候補3ZIPのPythonにはgetCRS/getCRSes直接呼出しなし。getLocalCRS/getRootCRS等とは区別する。間接呼出しとnative実行までの安全性は静的監査では確定しない。 | 中：CPU疎通でアクセス例外と正規観測経路を確認 |
| ユース部門の旋回率上限を全モードで左右共通化 | PlanarFighterの運動時clampとfromDirAndVel/dstDirを、pitch/yaw上下限の絶対値最大値による対称上限へ変更。本プロジェクトのオープン機体とは別。 | 低：ユースへ展開するときだけ再評価 |

説明の根拠は[evidence/README_v1.2.0.md](evidence/README_v1.2.0.md)末尾の変更履歴と、[diffs/](diffs/)。実候補の参照箇所・設定はagent_usage.jsonに保存した。降下旋回の不具合は今回のv1.2.0で新たに明記された**オープン部門の変更**であり、10/29の「旋回差はユース対象」というv1.1.0暫定告知だけの判断とは分ける。

## 環境と実験への扱い

Linuxの9wheelのうち変更はasrcaisim1とr8_contest_modelsの2個。ファイル名・package版はそれぞれ2.0.1/1.0.0のままで、native共有ライブラリが変わった。残り7wheel、requirements.txt、commonのミッション、配布Agent、src/fight.py、validator、学習サンプルPythonは配布ZIP同士で同一。package版表示やpipの既インストール判定だけでは新旧を識別できない。READMEは環境再構築を要求している。

進行中のPmix比較を途中から新版へ差し替えない。現在の結果・最終ZIPの検査はv1.1.0の実行条件に限定する。今回の公開レーティング低下をv1.2.0の影響へ帰属しない。対戦サーバーの切替日・現在の配布反映版は取得原票にないため未確認。

現在の同seed・固定初期条件の証明は旧版の証明として残す。新版ではIRST UUID順序がseedで再現しない可能性を最初から織り込み、まずAgentの角度再sort後の観測・行動・終局の反復変動を実測する。反復変動があっても失敗・不一致を許容するよう既存のnative中立性gateを緩めない。どの識別子/順序が比較に影響するかを記録し、新しい測定仕様として事前固定する。

## 次に行う検証（今回まだ実行しない）

1. 現在のCPU比較・全回収・選択ZIPを完了した後、独自修正を保持した差分移行を別コミット/別Inputとして準備する。新wheelとinstalled native bytes、Source/ミッション/評価コード/Input版のSHAを固定する。旧Dataset・旧Sourceを上書きしない。
2. Kaggle CPU/Python3.10/offline/CPU4でBenchMark同士の先頭1戦を全回収してから、R0と今回の候補のCPUロード・両陣営完走・cold行動3秒/メモリ7.5GiBを確認する。Agent制限経路と外部計測器を分けて監査する。
3. 左右対称の降下旋回テストと固定重みの観測/行動診断で、角度・高度・速度の応答差を比較する。IRSTは同じseedの複数反復と観測角度sort後の順序感度を調べる。左右操舵の手動補正を先に入れない。
4. 同じv1.2.0条件内でR0/Ctrain/Pmixを新seedで再評価する。旧版試合数・SE・採否検定を合算しない。対戦差の平均/SEとエラーを確認し、必要なら新版での再学習を別予算として設計する。再学習や改善をこの静的差分だけで確定しない。
5. 新版の実ZIP CPU/offline検査を終えるまで、旧ZIPについて新版の提出互換性や現行サーバーでの正常動作を認定しない。

## 保持・検証記録

本学習は全回収・独立精算済みで、両mainディレクトリ実保持は80,144,869bytes。既存の本学習原本1GiB予約内を、main保守256MiB＋新版2コピー/監査512MiB＋安全余白256MiBへ配分した。全保持予約17,033,478,972bytes/16GiBは不変。旧原本の削除、実行中CPUの凍結予算票変更、GPU追加、新版native実行はない。根拠票はretention_allocation.json。

回収/audit.py、全件明細/inventory.csv、配布/wheel比較manifest.json、独立検査verify.pyとverification.json。今回の作業ではローカルML/native/Rayを起動していない。実際の新版性能、行動時間、メモリ、オフライン完走、学習互換性は今後の課題。
