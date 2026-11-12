# 半減候補のSource固定・seed監査・native検証

**CPU契約検査とnative12戦の全回収・独立検査を完了。** 正式選択はR0を維持し、半減候補の性能改善は未確認。
半減候補ZIPは `1e270116590d25fa20af032bf5a17843d2c0d382947a0bb067382a3dbe2867ff`、重み339テンソルのファイルSHAは `09471c6d57be202913e498b9ba629690af0c247aae5dcae5d2769dd53572c143`。
重み・gate・critic・contextは変更せず、補正上限0.5→0.25とcheckpointの来歴だけを変更した。

## 実行・検証結果

- private CPU Source: **masahirotatsuta/defence-ai615 v1**。保存版の全API出力・実Notebook・Input・image・offlineを照合済み。
- CPU契約: 94保存観測すべてで補正が厳密に半分になり、gate/context/hidden/target/mask/critic/RNGは一致。base315を含む全339テンソルの不変とCPU strict loadを確認。最大補正0.2314818501。
- 新規native: B26/H4/C0×赤青×R0/半減候補の**12完走・error0**。先頭2戦の全回収検査後に後続10戦を実行。
- 全件の通常/計測replayでaction/NN/hidden/RNG一致。全観測は可逆XZ保存。公式CPU4/offline・行動3秒・RSS7.5GiBを維持。
- 最大公式行動 **0.877764890秒**、生成＋初回 **0.905749350秒**、最大RSS **1039204352bytes**。
- 全attemptの原票 **287ファイル/12446437bytes**を独立に全SHA再照合。新GPU・学習・性能標本加算・競技投稿は0。

実行器は`control.py`、全回収票は`completion.json`、独立再検査は`independent_check.json`。
native12は疎通/測定中立性の検査であり、平均得点の改善認定に使わない。

## seed監査と失敗原票

保存設定123,230ファイルとZIP内10,610項目を監査、native/resource/exploration/confirmation/ZIPの84seedを予約。
最初の監査は配布ZIP内の説明用schema2件をJSONとして読めず停止。失敗した監査票を`seed_audit_failed_001/`へ保持した。
両ファイルの唯一のseed行が`"seed": int`という型説明であることを内容とSHAで識別し、全123,230ファイルを再SHA照合した。
監査中に変化した6件の運用JSONも再解析し、設定seedの重複0を確認。Notebookの埋込gzip JSON/Pythonとrange宣言も追加検査済み。
`seed_binding.json`、`seed_audit_summary.json`、`seed_range_supplement.json`が正本。元台帳は変更していない。

## 予算・残る工程

着手時には前の55h40m全工程票が期限外だったため、今回の検証段階を15h/保持140MiB/GPU0へ切り出した。
旧未開始追試1502MiBを新票で再配分し、全保持予約15,724,483,313bytes/16GiB。旧予算・原本・失敗を保持。
今回段階の早い期限は`clock.json`、元の全研究期限は**11/14 11:57:41 JST**で不変。

後続73job/547戦の候補・Source・seed対応を`next_comparison_plan.json`へ準備した。
retry最大1件/全job lease最大4.5hとする残44h40mの代替予算は`next_design.md`と`next_budget_recheck.json`。
最遅着手は11/12 15:17:41 JST。新資源20の1.5倍予測・後続実行器の凍結検査・live/Input確認が未了で、性能は未起動。
native完了時点の期限判定は同票を参照し、成立しなくなった票でPOSTしない。

成果review ZIPは`final_artifact.json`。CPU検査済みの半減候補、コード、seed/予算票、全原票inventory、native/replay検査票を含む。
全観測streamと完全seed監査mapはローカル原本へ保持し、reviewにはSHAを含める。提出ZIPと取り違えない。
