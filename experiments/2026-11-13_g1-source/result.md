# G1 Agent実装・Source固定・seed監査 完了

G1のAgent接続、指定CPU環境の契約検査、新85seedの完全監査・予約を完了した。
**live対戦・性能比較は未実行、提出選択は既存R0を維持する。**

## 変更した箇所

実R0 ZIP（SHA62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13）の12ファイルを同一bytesで保持し、Agentのvalidate初期化とdeployのローカルturnコピーへ2hookを追加した。
追加は`g1_reference.py`と`g1_adapter.py`だけ。設計参照式と全定数は正本と同一bytes、315テンソルの重み、Policy、NN、hidden処理、上下、射撃、mask、安全処理を変更していない。
初期距離/味方fullNameによる1担当、残弾/死亡handoff、10km周回、接近予測迎撃、60→40km帰投、自機MWS優先、試合初期化を接続した。護衛MWSや敵内部情報を使わない。
実MotionStateのbody水平変換とruntimeのラジアン旋回テーブルを使い、Policy返却辞書は変更しない。適用した旋回は元deployがlast_action_obsへ記録する。

## 検証の範囲

- ローカルstdlib: 実deploy全体528条件、両色/味方順序48条件、5欠測/不正入力fallback、非bool旋回配列、resetを確認。ローカルにASRC/MLを起動していない。
- Kaggle `masahirotatsuta/defence-ai655` v1: offline CPU / Python3.10 / torch2.7.0 / v1.2.0の9wheel実bytesを確認。実MotionState・TeamOrigin・nljson・NumPy旋回配列で全deploy528条件と両色/順序48入力を照合した。
- 保存済みD1の両側128入力を元順序のまま通常/計測で厳密再生。行動・logits・hidden・RNG・mask・lazy/resetが元R0/B26の記録と一致。G1のNN入力が後のlive軌跡でも同じという意味ではない。
- 初回Source654は検査用MotionStateにCRSがなく停止した。失敗原票と凍結41ファイルを`revision1_frozen/`等へ保存。追加静的点検で見つけた実旋回配列のbool判定も修正し、nativeのJSON列挙順に検査cacheを合わせた。閾値・seed・重み・採否・公式制限を変更していない。
- 失敗を含む全43 API原票/540199bytesを回収し、別経路で全SHA・実4セル・Input・native wheel・可逆Agent AST・元12ファイル・全seed対応を照合した。

CPU数学/契約検査は、live試合での飛行、担当一致、MWS時の実回避、3秒/7.5GiBの公式対戦完走、INTERCEPTの成立、強さを証明しない。これらは次のnative/資源段階で検査する。

## 固定したもの

| 項目 | 固定値 |
|---|---|
| 確定Source | masahirotatsuta/defence-ai655 v1（private CPU/offline） |
| extension Source SHA256 | `368c054d394c7324f3352eb0132b6b62697425ae857676c0efb87eb23d1dfa8d` |
| G1候補ZIP SHA256 | `3a7f3a4dcb1b9b085c6fccdefe74ca4e594ee4e4f6f0acdaac85e9c1dff79de0` |
| G1候補 | 4001824bytes / 15flat / live未検証、ready扱い不可 |
| 新seed | native27971001–003、資源27972001–010、探索27973001–020、独立27974001–045、実ZIP27975001–007 |
| 全監査 | 127832設定ファイル＋ZIP内11515項目、2506固有Python/199埋込payload、衝突/未処理0 |
| 対応カード | 85slot→559カード、旧台帳/未使用旧seedは保持 |

全監査後に全sourceを再SHAし、変動した旧監視JSON6件だけ再解析して閉じた。CPPの未記録RNGまで非重複を保証するものではない。
将来の探索/追試seedも予約を消費済みと扱い、未解放だからと別案へ再利用しない。

## 予算・次に行うこと

前半pilot320MiBを新規予約し、全保持16466875121bytes/16GiB。D1等の未発効492MiB精算案は使っていない。
Source2 POST（初回失敗＋予約1回の修正）、新対戦0・GPU0・学習0・競技投稿0。Source retry残0、native CPU retry1は未使用予約として保持。
GPU累計73986.009秒/22h、元絶対期限 `2026-11-14T02:57:41.860551+00:00` は不変。前半段階期限は `2026-11-13T21:35:31.815031+00:00`。

次は[native接続条件](native_next.md)に従い、固定SourceのAgent bytesを維持した新しい計測Notebookを固定する。
残時間/各部予算を再予測し、Input/live枠を再確認してからR0先頭1対→G1先頭1対→残native8戦→資源20へ進む。
現在の`plan.json`はSource1件だけで完了、再起動しない。`prepared_jobs.json`のnative/資源/探索/追試/ZIPは未解放。
実迎撃未成立なら探索を解放せず、同seedで定数を掃引しない。全67h工程は元期限に収まらず未解放、追試360を削って採用しない。

監視はSource工程の全回収で終了。旧494/495だけ別監視・CPU2予約を継続する。
GitHubにはコード・Source・SHA/完了票を保存し、重みを含む候補ZIPと全API原票の本体はローカル/レビューZIPへ保持する。
