# HGL（L2＋HG）の実装と手元検査（作業中）

設計：[hg-design/design.md](../2026-12-08_hg-design/design.md)。いまあるのは引き金の参照実装 `helpers/hg_reference.py`（設計の根拠の集計 `hg_trigger_l2.py` が使ったものと同じbytes）と、`s1_reference.py`（RCL の候補ZIPと同じbytes）だけ。adapter・候補ZIP・手元検査・Host検査器 `hg_verify` はこれから。新しい対戦0、POST0。
