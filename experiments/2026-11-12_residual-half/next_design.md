# native検証後に残る全工程の再設計

元の55h40m票は今回の着手時点で期限外。Source/実装/nativeを実際に完了した後の工程を別途見積もる。
`next_budget_recheck.py`は実行器を起動せず、元期限11/14 11:57:41 JSTで成立するか再判定する。

候補の補正係数や339テンソル、seed、探索20/追試45の独立性、両相手正2SE/p≤.025・色別負2SE禁止は維持する。
資源20→探索160→通過時だけ独立追試360→実ZIP7→最終監査/export。通常CPU73job/547戦。
後続retryを最大1job（最大8戦、4.5h lease＋queue/回収1.5h）に限定する代替予算。
元の探索/追試jobには最大5h50mのleaseがあったため、そのまま4.5hとして計算しない。
新計画ではjob leaseを最大4.5hへ厳しくし、新資源の1.5倍予測がその上限に収まらない場合は性能POSTを拒否する。
今回のSource/native段階のretryとは別枠。再試行が必要でも予算を超えて無制限に起動しない。

残工程の壁時計予約は44h40m、最遅着手11/12 15:17:41 JST。現在時刻とnative完了時刻で再判定する。
新資源20で1.5倍予測が探索9h/追試18h・case3MiB・各job上限・非対戦1800秒・全残期限のすべてに入ることが必要。
従来の資源診断を新候補の実測へ流用せず、失敗や未完了を性能へ加算しない。

保持は後続1787MiB、今回の140MiBを全額保持したまま、旧完了探索の予約668MiBを128MiBへ精算する案。
全保持上界17,032,057,585bytes/16GiB。旧探索の全原票116,972,247bytesは保持する。
新GPU0。完全seed予約は今回の84seed票のうち、まだ実行していないresource/exploration/confirmation/ZIP範囲を継承する。

今回のSource/native指定に続く具体的な設計票。後続73job/547カードは`next_comparison_plan.json`へ固定候補/実Source/予約seedを対応させて準備した。
後続実行器への接続・凍結検査と新資源予測は未完。
`resource_launch_ready=false`、`performance_launch_ready=false`。成立しなくなった票でPOSTしない。
