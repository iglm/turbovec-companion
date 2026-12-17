[Español](README.md) · [English](README.en.md) · [中文](README.zh-CN.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [हिन्दी](README.hi.md)

<p align="center"><img src="assets/hero.svg" alt="turbovec-companion" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/upstream-turbovec-green" alt="turbovec">
  <img src="https://img.shields.io/badge/uso-cat%C3%A1logo%20DOI-orange" alt="DOI-Katalog">
</p>

# turbovec-companion

Companion des Hauses für [turbovec](https://github.com/RyanCodrai/turbovec): lokale semantische Suche im Katalog von **Lucas Mateo Tabares Franco** (14.842 Artikel und 115 Bücher mit DOI), mit DOI-Metadaten, Filter nach Thema und Sprache, Recall-Audit gegen exakte Suche und Reibungsregister.

Der saubere Fork lebt in [iglm/turbovec](https://github.com/iglm/turbovec), um Updates zu erhalten und Patches vorzubereiten. Dieser Companion ist der täglich genutzte, weil er unsere Verbesserungen enthält.

## Verifizierter Pilot (2026-12-12)

| Maß | Wert |
|---|---|
| Dokumente | 14.842 Artikel, 24 Themen |
| Dimension / Bits | 384 / 4-bit |
| Recall@10 vs exakt | 0,9667 |
| Mittlere Latenz | 0,39 ms |
| turbovec-Index | 3.473.620 Byte |
| Äquivalentes Float32 | 22.797.312 Byte (6,6×) |
| Sidecar Metadaten JSONL | 6.380.688 Byte (gzip: 1.962.711) |
| 2-bit: recall@10 / Index | 0,8833 / 1.848.628 Byte |

Embeddings des Piloten: deterministisches ES/EN-Hashing (Unigramme + Bigramme, Akzentfaltung, Stoppwörter), ohne Modell und ohne externen Dienst. Es ist die reproduzierbare Basislinie; ein echtes Modell kann sie ersetzen, ohne Index oder Metadaten zu ändern.

## Abläufe

```mermaid
flowchart LR
  A[CSV-Katalog DOI] --> B[Embeddings Hashing ES/EN]
  B --> C[IdMapIndex turbovec]
  A --> D[Sidecar JSONL id+DOI+Thema]
  C --> E[Suche + Allowlist Thema/Sprache]
  D --> E
  E --> F[Ergebnisse mit DOI]
```

```mermaid
flowchart TD
  A[Tägliche echte Nutzung] --> B{Reibung?}
  B -- Nein --> A
  B -- Ja --> C[Register in docs/FRICCIONES.md]
  C --> D[Minimal reproduzieren]
  D --> E{Tor: Lizenz, Duplikate, CONTRIBUTING}
  E --> F[Zuerst Issue; PR nur auf Einladung des Maintainers]
```

```mermaid
flowchart LR
  A[Produzent] --> B[Anderer Verifizierer]
  B --> C{Benannter Test?}
  C -- Ja --> D[Fertig]
  C -- Nein --> A
```

## Regeln

| Regel | Wie sie eingehalten wird |
|---|---|
| Ohne Test kein Fertig | Pilot mit gemessenem Recall, Latenz und Größen |
| Produzent ≠ Verifizierer | Unabhängige Prüfung vor Veröffentlichung |
| Sauberer Fork, lebendiger Companion | Fork für Updates; Companion für tägliche Nutzung |
| Issue vor PR | Upstream-CONTRIBUTING verlangt Issue und Einladung |
| Keine Geheimnisse in Dateien | Nur öffentliche DOI-Metadaten |
| DOI eindeutig, Fehler geschlossen | Duplikat im Katalog stoppt das Laden, auch wenn sich nur Groß-/Kleinschreibung ändert (stabile id wird kleingeschrieben) |
| Indizes niemals zu GitHub | `.gitignore` blockiert `*.tv`, `indices/`, Sidecars und Manifest; im Repo lebt nur der Code, private Korpora bleiben auf der Maschine |

Autor: **Lucas Mateo Tabares Franco**. MIT-Lizenz.

## Multi-Korpus überall (2026-12-12)

Anordnung von Lucas: es überall zu implementieren, immer. Ein Index pro Korpus, niemals vermischt:

| Korpus | Privatsphäre | Dokumente | Recall@10 | Latenz |
|---|---|---|---|---|
| Bücher (DOI-Artikel + Katalog) | öffentlich | 14.911 | 0,9333 | 0,56 ms |
| Gehirn (Regeln/Methodik) | privat | 1.321 | 0,9000 | 0,26 ms |
| Bezirk Río Pijao–Morro Azul | privat | 1.082 | 0,8000 | 0,21 ms |
| GemBridge (lokale Berichte) | privat | 2.631 | 0,9333 | 0,38 ms |

Schutz: privater Korpus lebt nur auf der Maschine (Verzeichnis 0700) und `export_guard` verweigert seine Veröffentlichung; persönliche Spalten (Name, Dokument, Telefon, E-Mail) werden niemals eingebettet oder gespeichert; geheimnisartig aussehende Fragmente werden bei der Aufnahme abgelehnt; doppelte ids schlagen geschlossen fehl. Private Indizes werden nicht zu GitHub hochgeladen: hier lebt nur der Code.

## Upstream-Issues ohne Warten auf den Maintainer angewendet (v0.4.0)

Die 26 offenen Issues von turbovec gelesen und die nützlichen Abmilderungen in unserer Schicht angewendet (`upstream_guards.py`, Detail in [docs/ISSUES-UPSTREAM-APLICADOS.md](docs/ISSUES-UPSTREAM-APLICADOS.md)): Sidecar `metadata.jsonl.gz` nur ids+Metadaten im Streaming (6.380.688 → 1.194.707 Byte im echten Katalog), nur bit_width 2/4, schwache Blockdimensionen abgelehnt, Suche pro Index serialisiert, Adds in begrenzten Chunks und Oversample 4× mit exaktem Kosinus-Rerank (Audit-recall@10 1,0 bei 5 ES-Anfragen). 18/18 Tests.

## Echte Embeddings + Recall + Privatsphäre (v0.3.0, 2026-12-12)

Echtes lokales Backend: `paraphrase-multilingual-MiniLM-L12-v2` (384d, ONNX über fastembed, Extra `[real]`), 100 % lokale Inferenz nach einmaligem Modell-Download; ES/EN-Hashing bleibt Basislinie ohne Download. Suche mit Oversample ×4 + exaktem Kosinus-Reranking: die Quantisierung wählt nur vor.

Benchmark deterministische Katalogstichprobe (n=990, 8 ES-Anfragen mit Synonymen, recall@10 vs exakt): Hashing 0,9500 → 0,9875 mit Rerank; echt 0,9625 → **1,0000** mit Rerank, Latenz 0,60 ms (Anfrage bereits eingebettet im Cache). Ehrliche Kosten: 990 Dokumente mit echtem Modell einzubetten dauerte auf dieser VM (1,5 CPU) ~177 s; Cache per Hash vermeidet erneutes Einbetten beim Neuaufbau. Semantisches Top-1 in spärlicher Stichprobe war gemischt: ohne größere beschriftete Bewertung wird keine semantische Überlegenheit erklärt.

Gehärtete Privatsphäre: privater Korpus lehnt externen Embedder ab (fail closed), Dateien des privaten Index 0600 / Verzeichnis 0700, erweiterte Geheimnis-Regex (Bearer, JWT, Google, Slack, Zugangsdaten in URL) und erweiterte persönliche Spalten (Mobiltelefon, WhatsApp, Eigentümer, Inhaber, NIT/RUT) niemals eingebettet oder gespeichert. Das Manifest registriert den genutzten Embedder.

## Hybrid Hashing + echt (v0.5.0, 2026-12-12)

Die große beschriftete Bewertung (14.842 Artikel, 70 ES-Anfragen) zeigte, dass kein Embedder in allem gewinnt: der echte gewinnt beim Thema (P@10 0,3958 vs 0,2625) und das Hashing bei Entität/Eigenname (0,4174 vs 0,3739). `HybridIndex` verschmilzt beide Rankings mit gleichgewichtiger RRF und Pool 400 pro Seite (jede Seite bleibt turbovec 4-bit mit Oversample ×4 und exaktem Rerank):

| System | P@10 alles | Thema | Entität | MRR | top-1 |
|---|---|---|---|---|---|
| nur Hashing | 0,3643 | 0,2625 | 0,4174 | 0,6009 | 0,4857 |
| nur echt | 0,3814 | 0,3958 | 0,3739 | 0,5512 | 0,4571 |
| **Hybrid RRF Pool 400** | **0,5043** | **0,4250** | **0,5457** | **0,7566** | **0,6571** |
| Decke exakte RRF | 0,5200 | 0,4375 | 0,5630 | 0,7563 | 0,6571 |

Tieferer Pool hilft (100 → 0,4729; 200 → 0,4914; 400 → 0,5043), weil jede Seite auch tiefer vorwählt. Latenz mit neuer Anfrage: ~64 ms im Mittel (dominiert vom Einbetten der Anfrage mit dem echten Modell); mit gecachter Anfrage ~4 ms. Der Embeddings-Cache des echten Modells kann jetzt auf Platte persistieren (`disk_cache=`): Modellidentität verifiziert, nur Hash→Vektor, 0600, und der Neuaufbau des Katalog-Hybriden sinkt von ~23 min auf ~7 s. Privater Korpus lehnt auf beiden Seiten weiter externen Embedder ab.

---

*Abschluss (Revision 2026-12-13): aktiv und vom Haus gewartet. Nutzung: Abläufe und Regeln befolgen; private Korpora werden nur lokal indexiert und niemals miteinander vermischt. Keine Schlüssel, Tokens oder privaten Daten in diesem README; Geheimnisse leben außerhalb des Repositories, im sicheren Speicher. Autor: Lucas Mateo Tabares Franco.*

## Herkunftscredit

Dank an **RyanCodrai** und die Beitragenden von [turbovec](https://github.com/RyanCodrai/turbovec), einem Projekt unter MIT-Lizenz, zu dem dieser Companion tägliche Nutzung und eigene Verbesserungen beiträgt.

## Chase trägt diesen Companion in sich (2026-12-15)

Chase, der leichte Go-Agent von Lucas Mateo Tabares Franco, integriert die turbovec-Technologie und die Verbesserungen dieses Companions in sein hybrides Gedächtnis (quantisierter Index 4-bit/2-bit, Oversample ×4 + exakter Rerank, BM25 + semantisch mit RRF, 0 Tokens), in reinem Go für sein einziges Binary neu implementiert. Detail: [docs/CHASE.md](docs/CHASE.md).

<!-- donaciones-lucas-mateo -->
## Unterstütze dieses Projekt

Dieses Projekt ist unter seiner Lizenz kostenlos und quelloffen und wird es bleiben. Wenn es dir nützlich ist und du die Arbeit von Lucas Mateo Tabares Franco unterstützen möchtest, kannst du freiwillig spenden. Eine Spende ist keine Voraussetzung für die Nutzung, kauft keine Funktionen oder keinen Support und ändert die Lizenz nicht.

- **Binance Pay ID (Binance-UID):** `73300140`

<details>
<summary>Spende mit Kryptowährungen</summary>

- **USDT (BEP20- / BNB-Smart-Chain-Netzwerk):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (Bitcoin-Netzwerk):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (Tron- / TRC20-Netzwerk; Mindesteinzahlung >0,99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Verwende nur das für jeden Vermögenswert angegebene Netzwerk; das Senden über ein anderes Netzwerk kann zum Verlust der Mittel führen.
</details>
