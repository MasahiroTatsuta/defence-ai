# Epochの読取りを修正して最初1対だけ確認

251の69原本を独立照合しb14c8aaへ保存後、別retry2へ診断用epoch取得を修正。
getEpoch()はEpochであり、その公開origin.valueがTT換算原点。Timeの引数なしtoTT()と混同しない。
実l50_viewに同じ型契約のスタブを渡し、配布C++ヘッダ/バインドも照合する回帰検査を追加。
通常/記録の同CPU順次・同2カード・seed26101501・Agent/重み/提出ZIP・3秒/7.5GiBを保持。
既存251/250は原本/失敗/lockを保存し、中立性の成功へ加算しない。
Input226 v1＋新版Dataset v1・固定image/Private/CPU/offlineを再GETで確認後、新slugへPOST一度。
最初1対だけを回収し、後続は自動開始しない。CPU再抽選や不都合な数値結果の破棄ではない。
