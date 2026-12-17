[Español](README.md) · [English](README.en.md) · [中文](README.zh-CN.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [हिन्दी](README.hi.md)

<p align="center"><img src="assets/hero.svg" alt="turbovec-companion" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/upstream-turbovec-green" alt="turbovec">
  <img src="https://img.shields.io/badge/uso-cat%C3%A1logo%20DOI-orange" alt="Catalogue DOI">
</p>

# turbovec-companion

Companion maison pour [turbovec](https://github.com/RyanCodrai/turbovec) : recherche sémantique locale du catalogue de **Lucas Mateo Tabares Franco** (14.842 articles et 115 livres avec DOI), avec métadonnées DOI, filtre par sujet et par langue, audit du recall face à la recherche exacte et registre des frictions.

Le fork propre vit dans [iglm/turbovec](https://github.com/iglm/turbovec) pour recevoir les mises à jour et préparer des correctifs. Ce companion est celui utilisé au quotidien parce qu'il contient nos améliorations.

## Pilote vérifié (2026-12-12)

| Mesure | Valeur |
|---|---|
| Documents | 14.842 articles, 24 sujets |
| Dimension / bits | 384 / 4-bit |
| Recall@10 vs exact | 0,9667 |
| Latence moyenne | 0,39 ms |
| Index turbovec | 3.473.620 octets |
| Float32 équivalent | 22.797.312 octets (6,6×) |
| Sidecar métadonnées JSONL | 6.380.688 octets (gzip : 1.962.711) |
| 2-bit : recall@10 / index | 0,8833 / 1.848.628 octets |

Embeddings du pilote : hachage déterministe ES/EN (unigrammes + bigrammes, pliage des accents, stopwords), sans modèle ni service externe. C'est la base reproductible ; un vrai modèle peut la remplacer sans changer l'index ni les métadonnées.

## Flux

```mermaid
flowchart LR
  A[Catalogue CSV DOI] --> B[Embeddings hachage ES/EN]
  B --> C[IdMapIndex turbovec]
  A --> D[Sidecar JSONL id+DOI+sujet]
  C --> E[Recherche + allowlist sujet/langue]
  D --> E
  E --> F[Résultats avec DOI]
```

```mermaid
flowchart TD
  A[Usage réel quotidien] --> B{Friction ?}
  B -- Non --> A
  B -- Oui --> C[Registre dans docs/FRICCIONES.md]
  C --> D[Reproduire au minimum]
  D --> E[Porte : licence, doublons, CONTRIBUTING]
  E --> F[Issue d'abord ; PR seulement sur invitation du maintainer]
```

```mermaid
flowchart LR
  A[Producteur] --> B[Vérificateur différent]
  B --> C{Test nommé ?}
  C -- Oui --> D[Terminé]
  C -- Non --> A
```

## Règles

| Règle | Comment elle est tenue |
|---|---|
| Sans test, pas de terminé | Pilote avec recall, latence et tailles mesurés |
| Producteur ≠ vérificateur | Revue indépendante avant publication |
| Fork propre, companion vivant | Fork pour les mises à jour ; companion pour l'usage quotidien |
| Issue avant PR | Le CONTRIBUTING upstream exige une issue et une invitation |
| Aucun secret dans les fichiers | Seulement des métadonnées DOI publiques |
| DOI unique, échec fermé | Un doublon dans le catalogue arrête le chargement, même si seules les majuscules changent (l'id stable passe en minuscules) |
| Les index ne vont jamais sur GitHub | `.gitignore` bloque `*.tv`, `indices/`, les sidecars et le manifeste ; dans le repo vit seulement le code, les corpus privés restent sur la machine |

Auteur : **Lucas Mateo Tabares Franco**. Licence MIT.

## Multi-corpus partout (2026-12-12)

Ordre de Lucas : l'implémenter partout, toujours. Un index par corpus, jamais mélangés :

| Corpus | Confidentialité | Documents | Recall@10 | Latence |
|---|---|---|---|---|
| livres (articles DOI + catalogue) | public | 14.911 | 0,9333 | 0,56 ms |
| cerveau (règles/méthodologie) | privé | 1.321 | 0,9000 | 0,26 ms |
| district Río Pijao–Morro Azul | privé | 1.082 | 0,8000 | 0,21 ms |
| GemBridge (rapports locaux) | privé | 2.631 | 0,9333 | 0,38 ms |

Gardes : le corpus privé vit seulement sur la machine (répertoire 0700) et `export_guard` refuse de le publier ; les colonnes personnelles (nom, document, téléphone, e-mail) ne sont jamais intégrées ni conservées ; les fragments ayant l'air de secrets sont refusés à l'ingestion ; les ids en double échouent fermé. Les index privés ne montent pas sur GitHub : ici vit seulement le code.

## Issues upstream appliquées sans attendre le maintainer (v0.4.0)

Les 26 issues ouvertes de turbovec ont été lues et les atténuations utiles appliquées dans notre couche (`upstream_guards.py`, détail dans [docs/ISSUES-UPSTREAM-APLICADOS.md](docs/ISSUES-UPSTREAM-APLICADOS.md)) : sidecar `metadata.jsonl.gz` avec seulement ids+métadonnées en streaming (6.380.688 → 1.194.707 octets dans le catalogue réel), seulement bit_width 2/4, dimensions de bloc faible refusées, recherche sérialisée par index, adds en chunks bornés et oversample 4× avec rerank cosinus exact (recall@10 d'audit 1,0 sur 5 requêtes ES). 18/18 tests.

## Embeddings réels + recall + confidentialité (v0.3.0, 2026-12-12)

Backend réel local : `paraphrase-multilingual-MiniLM-L12-v2` (384d, ONNX via fastembed, extra `[real]`), inférence 100 % locale après le téléchargement unique du modèle ; le hachage ES/EN reste la base sans téléchargement. Recherche avec oversample ×4 + reranking cosinus exact : la quantification ne fait que présélectionner.

Benchmark sur échantillon déterministe du catalogue (n=990, 8 requêtes ES avec synonymes, recall@10 vs exact) : hachage 0,9500 → 0,9875 avec rerank ; réel 0,9625 → **1,0000** avec rerank, latence 0,60 ms (requête déjà intégrée en cache). Coût honnête : intégrer 990 documents avec le modèle réel a pris ~177 s sur cette VM (1,5 CPU) ; le cache par hachage évite de réintégrer lors d'une reconstruction. Le top-1 sémantique sur un échantillon clairsemé a été mixte : aucune supériorité sémantique n'est déclarée sans une évaluation étiquetée plus grande.

Confidentialité durcie : le corpus privé refuse un embedder externe (fail closed), fichiers de l'index privé 0600 / répertoire 0700, regex de secrets élargie (Bearer, JWT, Google, Slack, identifiants dans l'URL) et colonnes personnelles élargies (mobile, WhatsApp, propriétaire, titulaire, NIT/RUT) jamais intégrées ni conservées. Le manifeste enregistre l'embedder utilisé.

## Hybride hachage + réel (v0.5.0, 2026-12-12)

La grande évaluation étiquetée (14.842 articles, 70 requêtes ES) a montré qu'aucun embedder ne gagne partout : le réel gagne sur le sujet (P@10 0,3958 vs 0,2625) et le hachage sur l'entité/nom propre (0,4174 vs 0,3739). `HybridIndex` fusionne les deux classements avec un RRF à poids égaux et un pool de 400 par côté (chaque côté reste turbovec 4-bit avec oversample ×4 et rerank exact) :

| Système | P@10 tout | sujet | entité | MRR | top-1 |
|---|---|---|---|---|---|
| hachage seul | 0,3643 | 0,2625 | 0,4174 | 0,6009 | 0,4857 |
| réel seul | 0,3814 | 0,3958 | 0,3739 | 0,5512 | 0,4571 |
| **hybride RRF pool 400** | **0,5043** | **0,4250** | **0,5457** | **0,7566** | **0,6571** |
| plafond RRF exact | 0,5200 | 0,4375 | 0,5630 | 0,7563 | 0,6571 |

Un pool plus profond aide (100 → 0,4729 ; 200 → 0,4914 ; 400 → 0,5043) parce que chaque côté présélectionne aussi plus profondément. Latence avec une nouvelle requête : ~64 ms en moyenne (dominée par l'intégration de la requête avec le modèle réel) ; avec requête en cache ~4 ms. Le cache d'embeddings du modèle réel peut maintenant persister sur disque (`disk_cache=`) : identité du modèle vérifiée, seulement hash→vecteur, 0600, et reconstruire l'hybride du catalogue passe de ~23 min à ~7 s. Le corpus privé refuse toujours un embedder externe des deux côtés.

---

*Clôture (révision 2026-12-13) : actif et maintenu par la maison. Usage : suivre Flux et Règles ; les corpus privés ne s'indexent qu'en local et ne se mélangent jamais entre eux. Aucune clé, aucun jeton ni donnée privée dans ce README ; les secrets vivent hors du dépôt, dans le coffre sécurisé. Auteur : Lucas Mateo Tabares Franco.*

## Crédit d'origine

Merci à **RyanCodrai** et aux contributeurs de [turbovec](https://github.com/RyanCodrai/turbovec), projet sous licence MIT, auquel ce companion apporte un usage quotidien et ses propres améliorations.

## Chase emporte ce companion en lui (2026-12-15)

Chase, l'agent léger en Go de Lucas Mateo Tabares Franco, intègre la technologie turbovec et les améliorations de ce companion dans sa mémoire hybride (index quantifié 4-bit/2-bit, oversample ×4 + rerank exact, BM25 + sémantique avec RRF, 0 tokens), réimplémentées en Go pur pour son binaire unique. Détail : [docs/CHASE.md](docs/CHASE.md).

<!-- donaciones-lucas-mateo -->
## Soutenez ce projet

Ce projet est gratuit et open source sous sa licence, et il le restera. S'il vous est utile et que vous souhaitez soutenir le travail de Lucas Mateo Tabares Franco, vous pouvez faire un don volontaire. Donner n'est pas une condition pour l'utiliser, n'achète ni fonctions ni support, et ne change pas la licence.

- **Binance Pay ID (UID Binance) :** `73300140`

<details>
<summary>Don en cryptomonnaies</summary>

- **USDT (réseau BEP20 / BNB Smart Chain) :** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (réseau Bitcoin) :** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (réseau Tron / TRC20 ; dépôt minimum >0,99 TRX) :** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Utilisez uniquement le réseau indiqué pour chaque actif ; envoyer par un autre réseau peut entraîner la perte des fonds.
</details>
