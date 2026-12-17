[Español](README.md) · [English](README.en.md) · [中文](README.zh-CN.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [हिन्दी](README.hi.md)

<p align="center"><img src="assets/hero.svg" alt="turbovec-companion" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/upstream-turbovec-green" alt="turbovec">
  <img src="https://img.shields.io/badge/uso-cat%C3%A1logo%20DOI-orange" alt="DOIカタログ">
</p>

# turbovec-companion

[turbovec](https://github.com/RyanCodrai/turbovec) のための自家製コンパニオン：**Lucas Mateo Tabares Franco** のカタログ（DOI付き記事14.842本と書籍115冊）のローカル意味検索で、DOIメタデータ、テーマと言語によるフィルタ、完全一致検索に対するrecall監査、摩擦の記録を備えています。

クリーンなforkは [iglm/turbovec](https://github.com/iglm/turbovec) にあり、更新の受け取りとパッチの準備に使います。このコンパニオンは私たちの改良を含むため、日常的に使われています。

## 検証済みパイロット（2026-12-12）

| 指標 | 値 |
|---|---|
| 文書 | 記事14.842本、24テーマ |
| 次元 / ビット | 384 / 4-bit |
| Recall@10（完全一致比） | 0,9667 |
| 平均レイテンシ | 0,39 ms |
| turbovecインデックス | 3.473.620バイト |
| 等価なFloat32 | 22.797.312バイト（6,6×） |
| メタデータsidecar JSONL | 6.380.688バイト（gzip：1.962.711） |
| 2-bit：recall@10 / インデックス | 0,8833 / 1.848.628バイト |

パイロットのembeddings：決定論的なES/ENハッシュ（ユニグラム＋バイグラム、アクセントの畳み込み、ストップワード）で、モデルも外部サービスもありません。再現可能なベースラインであり、実モデルはインデックスもメタデータも変えずに置き換えられます。

## フロー

```mermaid
flowchart LR
  A[DOIカタログCSV] --> B[ES/ENハッシュEmbeddings]
  B --> C[turbovec IdMapIndex]
  A --> D[Sidecar JSONL id+DOI+テーマ]
  C --> E[検索 + テーマ/言語allowlist]
  D --> E
  E --> F[DOI付き結果]
```

```mermaid
flowchart TD
  A[日常の実使用] --> B{摩擦？}
  B -- いいえ --> A
  B -- はい --> C[docs/FRICCIONES.mdに記録]
  C --> D[最小限に再現]
  D --> E[関門：ライセンス、重複、CONTRIBUTING]
  E --> F[まずissue；PRはmaintainerの招待時のみ]
```

```mermaid
flowchart LR
  A[生産者] --> B[別の検証者]
  B --> C{名前のあるテスト？}
  C -- はい --> D[完了]
  C -- いいえ --> A
```

## ルール

| ルール | どう守るか |
|---|---|
| テストなしに完了なし | recall、レイテンシ、サイズを測定したパイロット |
| 生産者 ≠ 検証者 | 公開前の独立したレビュー |
| クリーンなfork、生きているコンパニオン | forkは更新用；コンパニオンは日常使用用 |
| PRの前にissue | 上流のCONTRIBUTINGはissueと招待を要求 |
| ファイルに秘密なし | 公開DOIメタデータのみ |
| DOIは一意、失敗は閉じる | カタログの重複は読み込みを止める。大文字小文字だけが違う場合も（安定idは小文字化） |
| インデックスは決してGitHubへ | `.gitignore`が`*.tv`、`indices/`、sidecar、マニフェストをブロック；リポジトリにはコードのみ、私的コーパスはマシンに残る |

著者：**Lucas Mateo Tabares Franco**。MITライセンス。

## どこでもマルチコーパス（2026-12-12）

Lucasの命令：あらゆる場所で、常に実装すること。コーパスごとに1つのインデックス、決して混ぜない：

| コーパス | プライバシー | 文書 | Recall@10 | レイテンシ |
|---|---|---|---|---|
| 書籍（DOI記事＋カタログ） | 公開 | 14.911 | 0,9333 | 0,56 ms |
| 脳（ルール/方法論） | 私的 | 1.321 | 0,9000 | 0,26 ms |
| Río Pijao–Morro Azul地区 | 私的 | 1.082 | 0,8000 | 0,21 ms |
| GemBridge（ローカル報告） | 私的 | 2.631 | 0,9333 | 0,38 ms |

ガード：私的コーパスはマシン上のみに存在し（ディレクトリ0700）、`export_guard`がその公開を拒否する；個人列（名前、書類、電話、メール）は決して埋め込まれず保存もされない；秘密らしく見える断片は取り込み時に拒否される；重複idは閉じて失敗する。私的インデックスはGitHubに上がらない：ここにはコードのみがある。

## maintainerを待たずに適用した上流issues（v0.4.0）

turbovecの開かれた26件のissuesを読み、有用な緩和策を私たちの層に適用した（`upstream_guards.py`、詳細は[docs/ISSUES-UPSTREAM-APLICADOS.md](docs/ISSUES-UPSTREAM-APLICADOS.md)）：sidecar `metadata.jsonl.gz`はid＋メタデータのみをストリーミング（実カタログで6.380.688 → 1.194.707バイト）、bit_widthは2/4のみ、弱いブロック次元は拒否、インデックスごとに検索を直列化、addsは有界チャンク、oversample 4×と正確なコサインrerank（ESクエリ5件で監査recall@10が1,0）。18/18テスト。

## 実embeddings＋recall＋プライバシー（v0.3.0、2026-12-12）

ローカルの実バックエンド：`paraphrase-multilingual-MiniLM-L12-v2`（384d、fastembed経由のONNX、extra `[real]`）、モデルの一度のダウンロード後は100%ローカル推論；ES/ENハッシュはダウンロード不要のベースラインとして残る。検索はoversample ×4＋正確なコサインreranking：量子化は事前選択のみを行う。

決定論的カタログサンプルのベンチマーク（n=990、同義語付きESクエリ8件、完全一致比recall@10）：ハッシュ0,9500 → rerankで0,9875；実モデル0,9625 → rerankで**1,0000**、レイテンシ0,60 ms（クエリは埋め込み済みでキャッシュ）。正直なコスト：実モデルで990文書を埋め込むのにこのVM（1,5 CPU）で約~177 sかかった；ハッシュによるキャッシュで再構築時の再埋め込みを避ける。疎なサンプルでの意味的top-1はまちまちだった：より大きなラベル付き評価なしに意味的優位性は宣言しない。

プライバシー強化：私的コーパスは外部embedderを拒否し（fail closed）、私的インデックスのファイルは0600／ディレクトリは0700、秘密の正規表現を拡大（Bearer、JWT、Google、Slack、URL内の資格情報）、拡大した個人列（携帯、WhatsApp、所有者、名義人、NIT/RUT）は決して埋め込まれず保存もされない。マニフェストは使用したembedderを記録する。

## ハッシュ＋実モデルのハイブリッド（v0.5.0、2026-12-12）

大規模なラベル付き評価（記事14.842本、ESクエリ70件）では、どのembedderもすべてに勝たないことが分かった：実モデルはテーマで勝ち（P@10 0,3958対0,2625）、ハッシュはエンティティ/固有名詞で勝つ（0,4174対0,3739）。`HybridIndex`は等重みRRFと各側400のプールで両ランキングを融合する（各側は依然としてturbovec 4-bitでoversample ×4と正確なrerank）：

| システム | P@10全体 | テーマ | エンティティ | MRR | top-1 |
|---|---|---|---|---|---|
| ハッシュのみ | 0,3643 | 0,2625 | 0,4174 | 0,6009 | 0,4857 |
| 実モデルのみ | 0,3814 | 0,3958 | 0,3739 | 0,5512 | 0,4571 |
| **ハイブリッドRRFプール400** | **0,5043** | **0,4250** | **0,5457** | **0,7566** | **0,6571** |
| 正確なRRFの上限 | 0,5200 | 0,4375 | 0,5630 | 0,7563 | 0,6571 |

より深いプールが役立つ（100 → 0,4729；200 → 0,4914；400 → 0,5043）。各側もより深く事前選択するためである。新しいクエリでのレイテンシ：平均~64 ms（実モデルによるクエリ埋め込みが支配）；キャッシュ済みクエリでは~4 ms。実モデルのembeddingsキャッシュはディスクに永続化できるようになった（`disk_cache=`）：モデル同一性を検証、hash→ベクトルのみ、0600、カタログハイブリッドの再構築は~23 minから~7 sに下がる。私的コーパスは両側で外部embedderを拒否し続ける。

---

*締め（2026-12-13改訂）：活発で、自家で保守されている。使用法：フローとルールに従うこと；私的コーパスはローカルでのみインデックスされ、決して互いに混ざらない。このREADMEに鍵、トークン、私的データはない；秘密はリポジトリの外、安全な保管庫に住む。著者：Lucas Mateo Tabares Franco。*

## 出典クレジット

**RyanCodrai**と[turbovec](https://github.com/RyanCodrai/turbovec)の貢献者に感謝する。MITライセンスのプロジェクトであり、このコンパニオンは日常使用と自前の改良を寄与する。

## Chaseはこのコンパニオンを内蔵する（2026-12-15）

Lucas Mateo Tabares Francoの軽量GoエージェントChaseは、turbovec技術とこのコンパニオンの改良をそのハイブリッド記憶に統合している（4-bit/2-bit量子化インデックス、oversample ×4＋正確なrerank、BM25＋RRFによる意味検索、0 tokens）。単一バイナリのために純Goで再実装した。詳細：[docs/CHASE.md](docs/CHASE.md)。

<!-- donaciones-lucas-mateo -->
## このプロジェクトを支援する

このプロジェクトはそのライセンスの下で無料かつオープンソースであり、今後もそうあり続けます。役に立つと感じ、Lucas Mateo Tabares Franco の仕事を支援したい場合は、任意で寄付できます。寄付は利用の条件ではなく、機能やサポートを購入するものでもなく、ライセンスを変更するものでもありません。

- **Binance Pay ID（Binance UID）：** `73300140`

<details>
<summary>暗号資産での寄付</summary>

- **USDT（BEP20 / BNB Smart Chain ネットワーク）：** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC（Bitcoin ネットワーク）：** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX（Tron / TRC20 ネットワーク；最低入金 >0,99 TRX）：** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

各資産に指定されたネットワークのみを使用してください。別のネットワークで送ると資金を失う可能性があります。
</details>
