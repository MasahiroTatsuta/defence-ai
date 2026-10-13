# H4最終ZIPの新版オフライン検査

ユーザーの「続き」に従い、再作成したH4提出ZIPの実体を使う4戦検査を実装した。
事前の戦略計画は1bbebd5。Agent・重み・ZIP自体は変更しない。

## 実装と開始前検査

- 固定ZIP `h4_20261013_candidate.zip` は15,433 bytes、SHA `7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5`。
  Notebookへ正確なZIPバイト列を埋め、出力に保存した同ZIPを新しいFinalH4 packageへ展開する。
- 244でBM Redの最初1戦、全回収・全原票合格後だけ245でBM Blueと短縮L50 Red/Blueの3戦。
  seed26101301、毎試合cold process、CPU4/offline/Private/固定新版Input・image、初回込み3秒・7.5 GiB。
- 4関数をKaggleの別processで呼出し、対戦中にも実際に使ったPolicyのFullName/class/module_file/SHAを色別に記録。
  4関数の事前呼出しprocessでstepやモデルwarmupを行わず、各対戦processへ状態を持ち込まない。
- Python3.10の軽量14群を合格。実ZIP/SHA/Probe・原票・NaN/empty/時間/RSS/CPU・scope復元・metadata・同色の実Policy出所、
  受理不明の再POST拒否と既開始系統回収、4戦前の成功フラグ拒否を確認。
  これはfixture・stubによる検査で、ローカルnative/モデル・実対戦を実行していない。
- Notebook4セルAST、全ソース/Notebookの固定SHA、既存ZIP/Desktopの同一性を確認。
  APIのGET一覧で244/245の不存在を確認し、POST直前にもInput版と不存在を再照合する。

**開始前時点：0/4実戦、最終ZIPのオフライン検査未完了、未提出。**
性能への標本加算は0、勝敗は動作確認の合格条件にしない。
開始・保存版設定・回収・独立検査の結果はこの後追記する。
