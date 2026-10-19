**2026-10-19追記：Kaggle上と回収後の独立監査で全8戦・4対の中立性検証が完了。25,125項目配賦を照合し、全実行を回収済み。実際の検査済み実行コード・原票・CSVは[全8戦の結果](../2026-10-19_reward-probe-remaining/result.md)を参照。以下は実装時点の記録。**

# D0：項目別報酬と計測の中立性

実装・軽量検査まで完了。**Kaggle native実行0/8、全挙動一致の実測は未確認**。
変更前コミットは`921bd991`。元のAgent/NN/重み/ZIP/報酬係数/シミュレータ本体は変更していない。

## 実装

- `reward_ast.py`：実Python報酬2クラスの15個の加減算を計測する。キー・旧値・右辺・代入を元と同じ順序で各1回だけ評価。`super()`の呼出し先も元クラスを保持する。ソースSHAや式の種類が変わると停止。
- `reward_probe.py`：R0の基本C++報酬も含む3 callbackを接続。C++本体は1回呼び、撃墜/墜落/場外/ゼロサムの項目から原順序で再計算し実値と照合する。その他が0となるR0・燃料消費無効という前提を検査し、未対応設定を拒否する。wheelの再ビルド・差替えはしない。
- `reward_ledger.py`：個機への遅延配賦もnative `Reward::onStepEnd`の順序で再生。個別項目をまとめたときの浮動小数点丸めだけを別項目で記録する。**原式の再生が実値と完全一致しない差を丸め項目で埋めることはできない**。
- `d0_worker.py`：既存のcold計測/NN・hidden・RNG・観測・行動・物理・イベント記録に接続。通常群と詳細群の両方で同じ学習報酬R0を有効化する。
- `verify_neutrality.py`：全ストリーム、時刻・行数・SHA、同CPU、初期/終端RNG、NN/hidden、全行動/物理/終局、返却報酬、項目配賦を検査。数値挙動に許容差を置かない。
- `run_d0.py`：Kaggle復元済みCPU環境で最初1対→回収監査→残り3対を段階実行する。1試合1800秒、全体5時間、3秒/7.5GiB、CPU4、offline、warmupなし、原票保持。APIへの起動送信・再試行機能は持たない。
- `summarize.py`：検査済み詳細原票をAgent/陣営/callback/式ごとの割引前合計CSVへ集計する。advantageの大きさや学習効果には読み替えない。

`runtime/`は、検査済み`timing_resume_j01.ipynb`（SHA固定）の38 helperを無変更で抽出したもの。以後の過去ファイルの変更に追従させない。現在の計時ゲートは公式応答3秒・RSS7.5GiBを採用し、旧保守上限も別欄で保持する。旧274を合格へ変更しない。

## 軽量確認

リポジトリルートで実行する。

```bash
.venv/bin/python -B experiments/2026-10-19_reward-probe/prepare.py
.venv/bin/python -B experiments/2026-10-19_reward-probe/test_probe.py
```

13群合格。ASRC・NumPy・Torch・Rayはロードしない。実Python報酬ASTの通常/計測版をstubで比較し、元C++呼出し回数はstubで確認する。実nativeのコールバック順・pybind dispatch・getter・厳密算術・時間・RSSが成功した証明ではない。

## 将来のKaggle実行

`plan.json`にseed26110100、固定C0/H4のZIPと全メンバーSHA、全8カードを保存済み。
順序はH4赤通常→詳細を最初の1対、その後H4青・固定L50赤青の各対。
固定L50相手も候補C0とは別パッケージ/Policy/hiddenにする。勝敗による重み/seedの選び直しはしない。

以下は**Kaggle上**で、新版CPU runtimeを復元し、指定環境/CPU/offline/Input版を照合してからのCLI。
`BASE_REPO`には既存CPU復元器の出力（`FinalL50/`、`H4/`、`src/`、`Agents/`、`common/`、`validate.py`が存在）が必要。
両packageは固定ZIPと全ファイルSHA一致しなければ実行しない。新Notebookの作成・Input binding・live preflight/API起動は今回行っていない。

```bash
/tmp/venv310/bin/python -B experiments/2026-10-19_reward-probe/run_d0.py run \
  --base-repo "$D0_BASE_REPO" --out /kaggle/working/d0_first \
  --stage first_pair
```

Macでこのrunは拒否される。最初1対のAPI全原票を`fetch_kernel.py`で別途回収し、保存版/実コード/環境/Inputも照合する。
回収原本は不変保存し、別の出力先で以下を実行する。

```bash
.venv/bin/python -B experiments/2026-10-19_reward-probe/run_d0.py audit-first \
  --raw "$D0_RECOVERED_FIRST" --out "$D0_LOCAL_AUDIT"
```

このCLIは原票全SHAと中立性を再検査するが、**Kaggle保存版metadataを取得・検証する機能はない**。
出力の`kaggle_saved_version_metadata_verified`はfalseのままとし、残6戦のゲートを解除しない。
次の実行準備でAPI保存版照合との接続が必要。falseを手作業でtrueへ編集してゲートを解除してはいけない。
ローカル原票検査とAPI保存版照合を両方通した回収票だけを後続へ渡す設計であり、今回は後続解除0。

実際にKaggleを起動する際は、起動→終了→全回収→独立検査まで同セッションで監視する。

## 出力と解釈

`reward_common.jsonl.gz`は通常/詳細で共通の返却報酬とcallback別内訳、`reward_components.jsonl.gz`は詳細側の項目配賦。
項目は元の加減算式単位で、Python側は式・行番号、C++側は`native.hit_score`等をラベルとする。`native.zero_sum`は敵側報酬の減算という1項目。
未発生・0の項目も台帳の対象。生存加点を勝利報酬へ混同しない。

```bash
.venv/bin/python -B experiments/2026-10-19_reward-probe/summarize.py \
  --match "$D0_RECOVERED_DETAIL_MATCH" --out "$D0_TERM_ANALYSIS"
```

元の公式CPU Fightは報酬callbackを無効化しているため、D0の通常群は「R0有効の診断対照」。報酬無効の公式対戦との同等性をこの2群比較だけで主張しない。
NNのPolicyへ敵役割や未観測位置を渡す経路は追加しない。終局の`finishedTime`は壁時計なので一致比較からのみ除き、両方の実値を保存する。
環境設定の差は詳細側3 callbackのclass名だけを許し、係数・間隔・Manager/Factoryのその他全キーは一致を要求する。

GPU側の項目別advantage/勾配内積の計測、R1学習の実装・実行、性能評価・採否は今回の範囲外。D0の8試合も性能標本に加算しない。
