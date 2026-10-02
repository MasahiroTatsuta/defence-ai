# 第4回の実行開始と回収待ち（2026-10-01）

**同日更新：接続復旧後に保存版4を回収済み。** 最後の40戦エラー0、全4回168戦の原本再検査と正式判定完了。
B42の優位は確認できず固定L50/提出ZIP維持。重複実行なし。
[第4回回収](part4_recovery_result.md) / [正式判定](final_result.md)。以下は回収前の開始・通信エラー記録。

最後の第4回40戦をdefence-ai12保存版4で開始した。
09:32:11 JSTに送信、09:32:37 JSTのAPIで `running` を確認。
その後の「回収」依頼時に環境がmanagedへ変更され、Kaggle APIへの通信がDNSエラーになった。
完走数・結果・現在の終了状態は未確認。第4回の原本は未回収で、再実行は不要。

## 実行開始時の照合

第4回Notebook/貼付4セル/固定40戦計画/全埋込みコードSHA/runner SHAを照合。
第1〜3回の保存済み2,175原本をサイズ/SHAで再検査し、128カードが固定計画先頭128件と一致することを確認した。
送信直前のdefence-ai12は保存版3/第3回の実4セルと一致、session complete。
Inputの最新保存版はdefence-ai4=2、defence-ai11=1で計画どおりだった。

Private・CPU・Internet Off、Inputは上記Output2点、seed26093025〜29の40戦。
初回モデル生成/ロード/推論を含む3秒、7.5 GiB、最大4コア、1試合10分、内部/外側6時間を維持。
前回と同じBearer認証でPOST kernels/pushを1回送信、保存版4/kernel ID136498243を返却。
invalid各sources/errorは空。保存後の実4セルSHA/保存版/入力2点/Private/CPU/Internet Offを照合した。
目安2〜4時間/上限6時間。開始自体はAPIで確認済みで、通信不通を理由に重複実行しない。

8原本は [part4_launch/](part4_launch/)。requestに認証ヘッダは保存せず、Notebookと実行設定だけを保存した。
ローカルでRay/シミュレータを起動していない。通信制限後のGit領域は読み取り専用のため、この記録は未コミット。

## 次の回収と正式判定

ネットワーク接続可能な環境で、fetch_kernel.pyの取得関数によりdefence-ai12保存版4を確認・回収する。
run IDの `cpu_b42_l50_p4_` 接頭辞/分割4/計画SHA/実4セル/SHAを確認し、旧第3回Outputを新結果へ計上しない。
成功・失敗とも原本を保存し、正常完走時はrecover_part.pyへ `--slug defence-ai12 --version 4 --part 4` を渡す。

その後、全4回168戦/84対の原本をinventoryのstored/SHAから一時領域へ再構成し、
checkpoints側のzip/重み/pycも元の相対パスに置いてverify_results.pyで全4回を検査・集計する。
旧132戦/再現戦/疎通8戦を本評価へ加算せず、20 seed単位のB42−L50対応差とSEで正式判定する。
候補が出ても独立追試が必要で、自動採用しない。

現在の確認済み実績は第1〜3回128戦/64対。第4回の未確認戦数を累計へ加算せず、性能not_evaluableを維持。
固定L50/提出ZIPは維持し、途中成績による停止/追加/採用をしない。

再回収確認（2026-10-01 12:35:20 JST）: kernels/statusへの接続をtimeout25秒で再試行したが、同じDNS/URLErrorで失敗。現在の終了状態/結果は未確認。再起動は行っていない。詳細は [part4_recovery_retry.json](part4_recovery_retry.json)。
