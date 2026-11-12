# 補正幅半減案・最終結果

最終選択: **R0**。資源20・条件付き固定比較・選択した実ZIP7戦を全回収/独立検査。
各段階の試合数は `{'exploration': 160, 'resource': 20, 'selected_ZIP': 7}`。原票2919ファイル/127356855bytesを全SHA再照合。
新GPU/学習/競技投稿0。候補は重み339テンソルを変更せず、補正幅0.5→0.25だけを事前固定した。

探索/追試の採否は`exploration_gate.json`/`confirmation_gate.json`（実行済みの段階のみ）。両相手正2SE/p≤.025と色別負2SE禁止を維持し、各段階を合算しない。
独立Decimal再計算は`independent_check.json`。最大公式行動0.837950979秒、最大RSS1042395136bytes。

提出用ZIP: `learnerr0_v120_20261112_ready.zip`、SHA `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`、4538975bytes。
submissionsとDesktopへ同一bytesを保存。改善確認済みはFalse。公開ランキング点や未知相手での改善へ換算しない。
元の期限・GPU22h・保持16GiB・CPU3＋旧2予約を維持した。旧494/495は別監視を継続。
