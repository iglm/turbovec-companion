[Español](README.md) · [English](README.en.md) · [中文](README.zh-CN.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [हिन्दी](README.hi.md)

<p align="center"><img src="assets/hero.svg" alt="turbovec-companion" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/upstream-turbovec-green" alt="turbovec">
  <img src="https://img.shields.io/badge/uso-cat%C3%A1logo%20DOI-orange" alt="Catálogo DOI">
</p>

# turbovec-companion

House companion for [turbovec](https://github.com/RyanCodrai/turbovec): local semantic search over the catalog of **Lucas Mateo Tabares Franco** (14,842 articles and 115 books with DOIs), with DOI metadata, filtering by topic and language, recall auditing against exact search, and a friction log.

The clean fork lives at [iglm/turbovec](https://github.com/iglm/turbovec) to receive updates and prepare patches. This companion is the one used every day because it carries our improvements.

## Verified pilot (2026-12-12)

| Measure | Value |
|---|---|
| Documents | 14,842 articles, 24 topics |
| Dimension / bits | 384 / 4-bit |
| Recall@10 vs. exact | 0.9667 |
| Mean latency | 0.39 ms |
| turbovec index | 3,473,620 bytes |
| Equivalent Float32 | 22,797,312 bytes (6.6×) |
| JSONL metadata sidecar | 6,380,688 bytes (gzip: 1,962,711) |
| 2-bit: recall@10 / index | 0.8833 / 1,848,628 bytes |

Pilot embeddings: deterministic ES/EN hashing (unigrams + bigrams, accent folding, stopwords), with no model and no external service. It is the reproducible baseline; a real model can replace it without changing the index or the metadata.

## Workflows

```mermaid
flowchart LR
  A[DOI catalog CSV] --> B[ES/EN hashing embeddings]
  B --> C[turbovec IdMapIndex]
  A --> D[JSONL sidecar id+DOI+topic]
  C --> E[Search + topic/language allowlist]
  D --> E
  E --> F[Results with DOI]
```

```mermaid
flowchart TD
  A[Daily real use] --> B{Friction?}
  B -- No --> A
  B -- Yes --> C[Log in docs/FRICCIONES.md]
  C --> D[Minimal reproduction]
  D --> E[Gate: license, duplicates, CONTRIBUTING]
  E --> F[Issue first; PR only by maintainer invitation]
```

```mermaid
flowchart LR
  A[Producer] --> B[Distinct verifier]
  B --> C{Named test?}
  C -- Yes --> D[Completed]
  C -- No --> A
```

## Rules

| Rule | How it is met |
|---|---|
| No test, no completion | Pilot with measured recall, latency, and sizes |
| Producer ≠ verifier | Independent review before publishing |
| Clean fork, living companion | Fork for updates; companion for daily use |
| Issue before PR | Upstream CONTRIBUTING requires an issue and an invitation |
| No secrets in files | Public DOI metadata only |
| Unique DOI, fail closed | A duplicate in the catalog stops loading, even if only the case differs (the stable id is lowercased) |
| Indexes never go to GitHub | `.gitignore` blocks `*.tv`, `indices/`, sidecars, and the manifest; only code lives in the repo, private corpora stay on the machine |

Author: **Lucas Mateo Tabares Franco**. MIT license.

## Multi-corpus everywhere (2026-12-12)

Lucas's order: implement it everywhere, always. One index per corpus, never mixed:

| Corpus | Privacy | Documents | Recall@10 | Latency |
|---|---|---|---|---|
| books (DOI articles + catalog) | public | 14,911 | 0.9333 | 0.56 ms |
| brain (rules/methodology) | private | 1,321 | 0.9000 | 0.26 ms |
| Río Pijao–Morro Azul district | private | 1,082 | 0.8000 | 0.21 ms |
| GemBridge (local reports) | private | 2,631 | 0.9333 | 0.38 ms |

Guards: a private corpus lives only on the machine (0700 directory) and `export_guard` refuses to publish it; personal columns (name, document, phone, email) are never embedded or stored; fragments that look like secrets are rejected on ingestion; duplicate ids fail closed. Private indexes are not uploaded to GitHub: only code lives here.

## Upstream issues applied without waiting for the maintainer (v0.4.0)

The 26 open turbovec issues were read and the useful mitigations were
applied in our layer (`upstream_guards.py`, details in
[docs/ISSUES-UPSTREAM-APLICADOS.md](docs/ISSUES-UPSTREAM-APLICADOS.md)):
a `metadata.jsonl.gz` sidecar with ids+metadata only, in streaming
(6,380,688 → 1,194,707 bytes on the real catalog), only bit_width 2/4,
weak-block dimensions rejected, search serialized per index,
adds in bounded chunks, and 4× oversample with exact cosine rerank
(audit recall@10 of 1.0 on 5 ES queries). 18/18 tests.

## Real embeddings + recall + privacy (v0.3.0, 2026-12-12)

Real local backend: `paraphrase-multilingual-MiniLM-L12-v2` (384d, ONNX via
fastembed, `[real]` extra), 100% local inference after a one-time model
download; ES/EN hashing remains as the no-download baseline. Search with
×4 oversample + exact cosine reranking: quantization only pre-selects.

Deterministic catalog sample benchmark (n=990, 8 ES queries with synonyms,
recall@10 vs. exact): hashing 0.9500 → 0.9875 with rerank; real 0.9625 →
**1.0000** with rerank, latency 0.60 ms (query already embedded in cache).
Honest cost: embedding 990 docs with the real model took ~177 s on this VM
(1.5 CPU); a hash-based cache avoids re-embedding on rebuild. Semantic
top-1 on the sparse sample was mixed: no semantic superiority is claimed
without a larger labeled evaluation.

Hardened privacy: a private corpus rejects an external embedder (fail
closed), private index files 0600 / directory 0700, expanded secret
regex (Bearer, JWT, Google, Slack, credentials in URLs), and expanded
personal columns (mobile, WhatsApp, owner, holder,
NIT/RUT) never embedded or stored. The manifest records the embedder used.

## Hashing + real hybrid (v0.5.0, 2026-12-12)

The large labeled evaluation (14,842 articles, 70 ES queries)
showed that no embedder wins at everything: the real one wins on topic
(P@10 0.3958 vs. 0.2625) and hashing wins on entity/proper name
(0.4174 vs. 0.3739). `HybridIndex` fuses both rankings with equal-weight
RRF and a pool of 400 per side (each side is still turbovec
4-bit with ×4 oversample and exact rerank):

| System | P@10 all | topic | entity | MRR | top-1 |
|---|---|---|---|---|---|
| hashing only | 0.3643 | 0.2625 | 0.4174 | 0.6009 | 0.4857 |
| real only | 0.3814 | 0.3958 | 0.3739 | 0.5512 | 0.4571 |
| **RRF hybrid pool 400** | **0.5043** | **0.4250** | **0.5457** | **0.7566** | **0.6571** |
| exact RRF ceiling | 0.5200 | 0.4375 | 0.5630 | 0.7563 | 0.6571 |

A deeper pool helps (100 → 0.4729; 200 → 0.4914; 400 → 0.5043)
because each side also pre-selects more deeply. Latency with a
new query: ~64 ms mean (dominated by embedding the query with the
real model); with a cached query ~4 ms. The real model's embedding
cache can now persist to disk (`disk_cache=`):
model identity verified, hash→vector only, 0600, and
rebuilding the catalog hybrid drops from ~23 min to ~7 s.
A private corpus still rejects an external embedder on both sides.

---

*Closing (review 2026-12-13): active and maintained by the house. Use: follow Workflows and Rules; private corpora are indexed only locally and are never mixed with each other. No keys, tokens, or private data in this README; secrets live outside the repository, in the secure vault. Author: Lucas Mateo Tabares Franco.*

## Origin credit

Thanks to **RyanCodrai** and the contributors of [turbovec](https://github.com/RyanCodrai/turbovec), an MIT-licensed project, to which this companion contributes daily use and its own improvements.

<!-- donaciones-lucas-mateo -->
## Support this project

This project is free and open source under its license, and it will stay that way. If you find it useful and want to support the work of Lucas Mateo Tabares Franco, you may make a voluntary donation. Donating is not required to use it, does not buy features or support, and does not change the license.

- **Binance Pay ID (Binance UID):** `73300140`

<details>
<summary>Cryptocurrency donation</summary>

- **USDT (BEP20 / BNB Smart Chain network):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (Bitcoin network):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (Tron / TRC20 network; minimum deposit >0.99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Use only the network shown for each asset; sending on another network may cause loss of funds.
</details>
