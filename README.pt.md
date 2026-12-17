[Español](README.md) · [English](README.en.md) · [中文](README.zh-CN.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [हिन्दी](README.hi.md)

<p align="center"><img src="assets/hero.svg" alt="turbovec-companion" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/upstream-turbovec-green" alt="turbovec">
  <img src="https://img.shields.io/badge/uso-cat%C3%A1logo%20DOI-orange" alt="Catálogo DOI">
</p>

# turbovec-companion

Companion da casa para [turbovec](https://github.com/RyanCodrai/turbovec): busca semântica local do catálogo de **Lucas Mateo Tabares Franco** (14.842 artigos e 115 livros com DOI), com metadados DOI, filtro por tema e idioma, auditoria de recall contra busca exata e registro de fricções.

O fork limpo vive em [iglm/turbovec](https://github.com/iglm/turbovec) para receber atualizações e preparar patches. Este companion é o que se usa no dia a dia porque tem as nossas melhorias.

## Piloto verificado (2026-12-12)

| Medida | Valor |
|---|---|
| Documentos | 14.842 artigos, 24 temas |
| Dimensão / bits | 384 / 4-bit |
| Recall@10 vs exato | 0,9667 |
| Latência média | 0,39 ms |
| Índice turbovec | 3.473.620 bytes |
| Float32 equivalente | 22.797.312 bytes (6,6×) |
| Sidecar metadados JSONL | 6.380.688 bytes (gzip: 1.962.711) |
| 2-bit: recall@10 / índice | 0,8833 / 1.848.628 bytes |

Embeddings do piloto: hashing determinista ES/EN (unigramas + bigramas, dobra de acentos, stopwords), sem modelo nem serviço externo. É a linha de base reproduzível; um modelo real pode substituí-la sem mudar índice nem metadados.

## Fluxos

```mermaid
flowchart LR
  A[Catálogo CSV DOI] --> B[Embeddings hashing ES/EN]
  B --> C[IdMapIndex turbovec]
  A --> D[Sidecar JSONL id+DOI+tema]
  C --> E[Busca + allowlist tema/idioma]
  D --> E
  E --> F[Resultados com DOI]
```

```mermaid
flowchart TD
  A[Uso real diário] --> B{Fricção?}
  B -- Não --> A
  B -- Sim --> C[Registro em docs/FRICCIONES.md]
  C --> D[Reproduzir mínimo]
  D --> E[Porta: licença, duplicados, CONTRIBUTING]
  E --> F[Issue primeiro; PR só por convite do maintainer]
```

```mermaid
flowchart LR
  A[Produtor] --> B[Verificador distinto]
  B --> C{Teste nomeado?}
  C -- Sim --> D[Concluído]
  C -- Não --> A
```

## Regras

| Regra | Como se cumpre |
|---|---|
| Sem teste não há concluído | Piloto com recall, latência e tamanhos medidos |
| Produtor ≠ verificador | Revisão independente antes de publicar |
| Fork limpo, companion vivo | Fork para atualizações; companion para uso diário |
| Issue antes de PR | CONTRIBUTING upstream exige issue e convite |
| Sem segredos em arquivos | Só metadados públicos DOI |
| DOI único, falha fechada | Duplicado no catálogo detém a carga, também se só mudam maiúsculas (o id estável passa a minúsculas) |
| Índices nunca no GitHub | `.gitignore` bloqueia `*.tv`, `indices/`, sidecars e manifesto; no repo vive só o código, os corpus privados ficam na máquina |

Autor: **Lucas Mateo Tabares Franco**. Licença MIT.

## Multi-corpus em tudo (2026-12-12)

Ordem de Lucas: implementar em tudo, sempre. Um índice por corpus, nunca misturados:

| Corpus | Privacidade | Documentos | Recall@10 | Latência |
|---|---|---|---|---|
| livros (artigos DOI + catálogo) | público | 14.911 | 0,9333 | 0,56 ms |
| cérebro (regras/metodologia) | privado | 1.321 | 0,9000 | 0,26 ms |
| distrito Río Pijao–Morro Azul | privado | 1.082 | 0,8000 | 0,21 ms |
| GemBridge (relatórios locais) | privado | 2.631 | 0,9333 | 0,38 ms |

Guardas: corpus privado vive só na máquina (diretório 0700) e `export_guard` recusa publicá-lo; colunas pessoais (nome, documento, telefone, e-mail) nunca são embutidas nem guardadas; fragmentos com cara de segredo são recusados ao ingerir; ids duplicados falham fechado. Os índices privados não sobem ao GitHub: aqui vive só o código.

## Issues upstream aplicados sem esperar o maintainer (v0.4.0)

Lidos os 26 issues abertos de turbovec e aplicadas na nossa camada as mitigações úteis (`upstream_guards.py`, detalhe em [docs/ISSUES-UPSTREAM-APLICADOS.md](docs/ISSUES-UPSTREAM-APLICADOS.md)): sidecar `metadata.jsonl.gz` só ids+metadados em streaming (6.380.688 → 1.194.707 bytes no catálogo real), só bit_width 2/4, dims de bloco fraco recusadas, busca serializada por índice, adds em chunks limitados e oversample 4× com rerank cosseno exato (recall@10 de auditoria 1,0 em 5 consultas ES). 18/18 testes.

## Embeddings reais + recall + privacidade (v0.3.0, 2026-12-12)

Backend real local: `paraphrase-multilingual-MiniLM-L12-v2` (384d, ONNX via fastembed, extra `[real]`), inferência 100% local após download único do modelo; hashing ES/EN fica como linha de base sem download. Busca com oversample ×4 + reranking cosseno exato: a quantização só pré-seleciona.

Benchmark amostra determinista catálogo (n=990, 8 consultas ES com sinônimos, recall@10 vs exato): hashing 0,9500 → 0,9875 com rerank; real 0,9625 → **1,0000** com rerank, latência 0,60 ms (consulta já embutida em cache). Custo honesto: embutir 990 docs com modelo real levou ~177 s nesta VM (1,5 CPU); cache por hash evita re-embutir ao reconstruir. Top-1 semântico em amostra esparsa foi misto: não se declara superioridade semântica sem avaliação rotulada maior.

Privacidade endurecida: corpus privado recusa embedder externo (fail closed), arquivos do índice privado 0600 / diretório 0700, regex de segredos ampliada (Bearer, JWT, Google, Slack, credenciais em URL) e colunas pessoais ampliadas (celular, WhatsApp, proprietário, titular, NIT/RUT) nunca embutidas nem guardadas. Manifesto registra embedder usado.

## Híbrido hashing + real (v0.5.0, 2026-12-12)

A avaliação rotulada grande (14.842 artigos, 70 consultas ES) mostrou que nenhum embedder ganha em tudo: o real ganha em tema (P@10 0,3958 vs 0,2625) e o hashing em entidade/nome próprio (0,4174 vs 0,3739). `HybridIndex` funde ambos rankings com RRF de pesos iguais e pool 400 por lado (cada lado continua sendo turbovec 4-bit com oversample ×4 e rerank exato):

| Sistema | P@10 tudo | tema | entidade | MRR | top-1 |
|---|---|---|---|---|---|
| hashing só | 0,3643 | 0,2625 | 0,4174 | 0,6009 | 0,4857 |
| real só | 0,3814 | 0,3958 | 0,3739 | 0,5512 | 0,4571 |
| **híbrido RRF pool 400** | **0,5043** | **0,4250** | **0,5457** | **0,7566** | **0,6571** |
| teto RRF exato | 0,5200 | 0,4375 | 0,5630 | 0,7563 | 0,6571 |

Pool mais profundo ajuda (100 → 0,4729; 200 → 0,4914; 400 → 0,5043) porque cada lado também pré-seleciona mais fundo. Latência com consulta nova: ~64 ms média (domina embutir a consulta com o modelo real); com consulta em cache ~4 ms. O cache de embeddings do modelo real agora pode persistir em disco (`disk_cache=`): identidade do modelo verificada, só hash→vetor, 0600, e reconstruir o híbrido do catálogo cai de ~23 min para ~7 s. Corpus privado continua recusando embedder externo nos dois lados.

---

*Fecho (revisão 2026-12-13): ativo e em manutenção pela casa. Uso: seguir Fluxos e Regras; os corpus privados indexam-se só em local e nunca se misturam entre si. Sem chaves, tokens nem dados privados neste README; os segredos vivem fora do repositório, no cofre seguro. Autor: Lucas Mateo Tabares Franco.*

## Crédito de origem

Obrigado a **RyanCodrai** e aos contribuidores de [turbovec](https://github.com/RyanCodrai/turbovec), projeto sob licença MIT, para o qual este companion aporta uso diário e melhorias próprias.

## Chase leva este companion dentro (2026-12-15)

Chase, o agente leve em Go de Lucas Mateo Tabares Franco, integra a tecnologia turbovec e as melhorias deste companion na sua memória híbrida (índice quantizado 4-bit/2-bit, oversample ×4 + rerank exato, BM25 + semântico com RRF, 0 tokens), reimplementadas em Go puro para o seu binário único. Detalhe: [docs/CHASE.md](docs/CHASE.md).

<!-- donaciones-lucas-mateo -->
## Apoie este projeto

Este projeto é gratuito e de código aberto sob a sua licença, e continuará sendo. Se ele for útil para você e quiser apoiar o trabalho de Lucas Mateo Tabares Franco, pode fazer uma doação voluntária. Doar não é requisito para usá-lo, não compra funções nem suporte, e não muda a licença.

- **Binance Pay ID (UID da Binance):** `73300140`

<details>
<summary>Doação com criptomoedas</summary>

- **USDT (rede BEP20 / BNB Smart Chain):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (rede Bitcoin):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (rede Tron / TRC20; depósito mínimo >0,99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Use apenas a rede indicada para cada ativo; enviar por outra rede pode causar a perda dos fundos.
</details>
