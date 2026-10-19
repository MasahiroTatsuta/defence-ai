**2026-10-19追記：Kaggle上と回収後の独立監査で全8戦・4対の中立性検証が完了。25,125項目配賦を照合し、全実行を回収済み。実際の検査済み実行コード・原票・CSVは[全8戦の結果](../2026-10-19_reward-probe-remaining/result.md)を参照。以下は実装時点の記録。**

# 項目別報酬計測・中立性検査の実装（2026-10-19）

変更前を`921bd991`へ保存後、D0専用の計測・台帳・検査器・段階実行CLIを実装した。
元Agent/NN/重み/提出ZIP/報酬係数/シミュレータ本体は変更していない。

Python2報酬クラスの15加減算を元の評価順・各1回で計測し、C++基本報酬は元処理を1回呼んでR0限定の項目再計算と照合する。
TeamRewardの非同期配賦・ゼロサム・個機生存/命中/墜落/場外等をcallback別・式別に記録する。
項目をまとめた際の丸めは別欄に残すが、原式の順序再生とnativeの不一致を残差で通すことはできない。

通常/詳細の返却報酬、観測・NN/hidden・RNG・全行動・物理・イベント・終局を厳密比較する検査器を実装。
環境差は3個の計測callback class名だけを許可。壁時計`finishedTime`だけは保存したうえで終局挙動の一致比較から除く。
返却報酬の行数・時刻は物理stepに対応させ、欠損/重複/NaN・不完全出力を拒否する。
既存計時の保守上限は別に保持し、公式3秒/RSS7.5GiB・CPU4・offline・warmupなしを固定した。旧274を再分類しない。

軽量13群に合格。実Python報酬ASTの通常/計測版の一致、キー/RHSの1回評価、super呼出し1回、非同期TeamReward、
C++接続stubの元callback1回、設定/式/非有限値/未記録変更/ログ切断/欠損/重複/項目改変の拒否、ローカルnative起動拒否を確認。
既存の検査済みNotebookから38 helperをbyte一致で抽出し、固定C0/H4のZIP全SHA・seed26110100・8カードを準備した。

**Kaggle native 0/8、今回の学習/新規対戦/API/POST/投稿/性能追加0。**
これは実装とstub検査の完了であり、実pybind dispatch・C++算術・callback順序・全挙動一致・実時間/RSSの実測はまだない。
GPU側のadvantage/勾配計測・R1学習も行っていない。

次は新Notebook/Input/runtimeのbinding・live条件の確認、最初H4赤の通常/詳細2戦、全回収・保存版照合・独立監査。
その合格後だけ残3対6戦。API保存版照合と後続ゲートの接続は未実装で、ローカル監査票のAPI確認欄をfalseのまま残し、後続は解除しない。
実際に起動した場合は終了・全回収・検査まで同セッションの監視を継続する。

実装・使用方法：[README.md](README.md)、設定とカード：[plan.json](plan.json)、固定SHA：[binding.json](binding.json)、検査票：[verification.json](verification.json)。
