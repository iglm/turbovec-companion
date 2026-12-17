[Español](README.md) · [English](README.en.md) · [中文](README.zh-CN.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [हिन्दी](README.hi.md)

<p align="center"><img src="assets/hero.svg" alt="turbovec-companion" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/upstream-turbovec-green" alt="turbovec">
  <img src="https://img.shields.io/badge/uso-cat%C3%A1logo%20DOI-orange" alt="DOI 目录">
</p>

# turbovec-companion

本机构为 [turbovec](https://github.com/RyanCodrai/turbovec) 制作的 companion：对 **Lucas Mateo Tabares Franco** 的目录（14.842 篇文章和 115 本带 DOI 的书）进行本地语义搜索，带有 DOI 元数据、按主题和语言过滤、相对于精确搜索的 recall 审计，以及摩擦记录。

干净的 fork 位于 [iglm/turbovec](https://github.com/iglm/turbovec)，用于接收更新和准备补丁。这个 companion 是日常使用的，因为它包含我们的改进。

## 已验证的试点（2026-12-12）

| 指标 | 值 |
|---|---|
| 文档 | 14.842 篇文章，24 个主题 |
| 维度 / 位数 | 384 / 4-bit |
| Recall@10（相对于精确搜索） | 0,9667 |
| 平均延迟 | 0,39 ms |
| turbovec 索引 | 3.473.620 字节 |
| 等效 Float32 | 22.797.312 字节（6,6×） |
| 元数据 sidecar JSONL | 6.380.688 字节（gzip：1.962.711） |
| 2-bit：recall@10 / 索引 | 0,8833 / 1.848.628 字节 |

试点的 embeddings：确定性的 ES/EN 哈希（一元组 + 二元组、重音折叠、停用词），没有模型也没有外部服务。这是可复现的基线；真实模型可以替换它而不改变索引或元数据。

## 流程

```mermaid
flowchart LR
  A[DOI 目录 CSV] --> B[ES/EN 哈希 Embeddings]
  B --> C[turbovec IdMapIndex]
  A --> D[Sidecar JSONL id+DOI+主题]
  C --> E[搜索 + 主题/语言 allowlist]
  D --> E
  E --> F[带 DOI 的结果]
```

```mermaid
flowchart TD
  A[日常真实使用] --> B{有摩擦？}
  B -- 否 --> A
  B -- 是 --> C[记录在 docs/FRICCIONES.md]
  C --> D[最小复现]
  D --> E[关卡：许可证、重复、CONTRIBUTING]
  E --> F[先提 issue；仅应 maintainer 邀请才提 PR]
```

```mermaid
flowchart LR
  A[生产者] --> B[不同的验证者]
  B --> C{有具名测试？}
  C -- 是 --> D[已完成]
  C -- 否 --> A
```

## 规则

| 规则 | 如何履行 |
|---|---|
| 没有测试就没有完成 | 试点测量了 recall、延迟和大小 |
| 生产者 ≠ 验证者 | 发布前独立审查 |
| 干净的 fork，活的 companion | fork 用于更新；companion 用于日常使用 |
| 先 issue 后 PR | 上游 CONTRIBUTING 要求先提 issue 并受邀请 |
| 文件中无秘密 | 只有公开的 DOI 元数据 |
| DOI 唯一，失败即关闭 | 目录中的重复会停止加载，即使只是大小写不同（稳定 id 转为小写） |
| 索引永不上传 GitHub | `.gitignore` 阻止 `*.tv`、`indices/`、sidecar 和清单；仓库中只有代码，私有语料留在本机 |

作者：**Lucas Mateo Tabares Franco**。MIT 许可证。

## 处处多语料（2026-12-12）

Lucas 的命令：在一切地方、始终实现它。每个语料一个索引，永不混合：

| 语料 | 隐私 | 文档 | Recall@10 | 延迟 |
|---|---|---|---|---|
| 书籍（DOI 文章 + 目录） | 公开 | 14.911 | 0,9333 | 0,56 ms |
| 大脑（规则/方法论） | 私有 | 1.321 | 0,9000 | 0,26 ms |
| Río Pijao–Morro Azul 区 | 私有 | 1.082 | 0,8000 | 0,21 ms |
| GemBridge（本地报告） | 私有 | 2.631 | 0,9333 | 0,38 ms |

防护：私有语料只存在于本机（目录 0700），`export_guard` 拒绝发布它；个人列（姓名、证件、电话、邮箱）永不嵌入也不保存；看起来像秘密的片段在摄入时被拒绝；重复 id 失败即关闭。私有索引不上传 GitHub：这里只有代码。

## 无需等待 maintainer 即应用的上游 issues（v0.4.0）

阅读了 turbovec 的 26 个开放 issues，并在我们的层中应用了有用的缓解措施（`upstream_guards.py`，详情见 [docs/ISSUES-UPSTREAM-APLICADOS.md](docs/ISSUES-UPSTREAM-APLICADOS.md)）：sidecar `metadata.jsonl.gz` 仅含 id+元数据并流式处理（真实目录中 6.380.688 → 1.194.707 字节），仅 bit_width 2/4，拒绝弱块维度，每个索引串行化搜索，有界 chunk 的 adds，以及 4× oversample 加精确余弦 rerank（5 个 ES 查询的审计 recall@10 为 1,0）。18/18 项测试。

## 真实 embeddings + recall + 隐私（v0.3.0，2026-12-12）

本地真实后端：`paraphrase-multilingual-MiniLM-L12-v2`（384d，经 fastembed 的 ONNX，额外项 `[real]`），模型一次性下载后 100% 本地推理；ES/EN 哈希保留为无需下载的基线。搜索使用 oversample ×4 + 精确余弦 reranking：量化只做预选。

确定性目录样本基准（n=990，8 个带同义词的 ES 查询，相对于精确搜索的 recall@10）：哈希 0,9500 → 加 rerank 后 0,9875；真实模型 0,9625 → 加 rerank 后 **1,0000**，延迟 0,60 ms（查询已嵌入并缓存）。诚实的成本：在这台 VM（1,5 CPU）上用真实模型嵌入 990 个文档约需 ~177 s；按哈希缓存可避免重建时重新嵌入。稀疏样本中的语义 top-1 结果不一：没有更大的标注评估，不宣称语义优越性。

隐私强化：私有语料拒绝外部 embedder（fail closed），私有索引文件 0600 / 目录 0700，扩大的秘密正则（Bearer、JWT、Google、Slack、URL 中的凭据），以及扩大的个人列（手机、WhatsApp、所有者、持有人、NIT/RUT）永不嵌入也不保存。清单记录所用的 embedder。

## 哈希 + 真实模型混合（v0.5.0，2026-12-12）

大型标注评估（14.842 篇文章，70 个 ES 查询）表明没有一种 embedder 在一切方面获胜：真实模型在主题上获胜（P@10 0,3958 对 0,2625），哈希在实体/专有名词上获胜（0,4174 对 0,3739）。`HybridIndex` 以等权重 RRF 和每侧 400 的池融合两个排名（每侧仍是 turbovec 4-bit，oversample ×4 加精确 rerank）：

| 系统 | P@10 全部 | 主题 | 实体 | MRR | top-1 |
|---|---|---|---|---|---|
| 仅哈希 | 0,3643 | 0,2625 | 0,4174 | 0,6009 | 0,4857 |
| 仅真实模型 | 0,3814 | 0,3958 | 0,3739 | 0,5512 | 0,4571 |
| **混合 RRF 池 400** | **0,5043** | **0,4250** | **0,5457** | **0,7566** | **0,6571** |
| 精确 RRF 上限 | 0,5200 | 0,4375 | 0,5630 | 0,7563 | 0,6571 |

更深的池有帮助（100 → 0,4729；200 → 0,4914；400 → 0,5043），因为每侧也预选得更深。新查询的延迟：平均 ~64 ms（由真实模型嵌入查询主导）；缓存查询 ~4 ms。真实模型的 embeddings 缓存现在可以持久化到磁盘（`disk_cache=`）：验证模型身份，仅 hash→向量，0600，重建目录混合索引从 ~23 min 降到 ~7 s。私有语料在两侧仍拒绝外部 embedder。

---

*结语（2026-12-13 修订）：活跃并由本机构维护。使用：遵循流程和规则；私有语料只在本地索引，永不互相混合。本 README 中没有密钥、令牌或私有数据；秘密存放在仓库之外的安全存储中。作者：Lucas Mateo Tabares Franco。*

## 来源致谢

感谢 **RyanCodrai** 和 [turbovec](https://github.com/RyanCodrai/turbovec) 的贡献者，该项目采用 MIT 许可证；这个 companion 为它贡献日常使用和自身的改进。

## Chase 将这个 companion 包含在内（2026-12-15）

Chase，Lucas Mateo Tabares Franco 的轻量 Go 智能体，在其混合记忆中集成了 turbovec 技术和这个 companion 的改进（4-bit/2-bit 量化索引、oversample ×4 + 精确 rerank、BM25 + 语义 RRF、0 tokens），以纯 Go 为其单一二进制重新实现。详情：[docs/CHASE.md](docs/CHASE.md)。

<!-- donaciones-lucas-mateo -->
## 支持本项目

本项目在其许可证下免费且开源，并将一直如此。如果它对你有用，并且你想支持 Lucas Mateo Tabares Franco 的工作，可以自愿捐赠。捐赠不是使用本项目的条件，不购买功能或支持，也不改变许可证。

- **Binance Pay ID（Binance UID）：** `73300140`

<details>
<summary>加密货币捐赠</summary>

- **USDT（BEP20 / BNB Smart Chain 网络）：** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC（Bitcoin 网络）：** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX（Tron / TRC20 网络；最低存款 >0,99 TRX）：** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

请仅使用每种资产指定的网络；通过其他网络发送可能导致资金损失。
</details>
