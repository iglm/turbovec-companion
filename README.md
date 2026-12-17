[Español](README.md) · [English](README.en.md) · [中文](README.zh-CN.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [हिन्दी](README.hi.md)

<p align="center"><img src="assets/hero.svg" alt="turbovec-companion" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/upstream-turbovec-green" alt="turbovec">
  <img src="https://img.shields.io/badge/uso-cat%C3%A1logo%20DOI-orange" alt="Catálogo DOI">
</p>

# turbovec-companion

Companion de la casa para [turbovec](https://github.com/RyanCodrai/turbovec): búsqueda semántica local del catálogo de **Lucas Mateo Tabares Franco** (14.842 artículos y 115 libros con DOI), con metadatos DOI, filtro por tema e idioma, auditoría de recall contra búsqueda exacta y registro de fricciones.

El fork limpio vive en [iglm/turbovec](https://github.com/iglm/turbovec) para recibir actualizaciones y preparar parches. Este companion es el que se usa a diario porque tiene nuestras mejoras.

## Piloto verificado (2026-12-12)

| Medida | Valor |
|---|---|
| Documentos | 14.842 artículos, 24 temas |
| Dimensión / bits | 384 / 4-bit |
| Recall@10 vs exacto | 0,9667 |
| Latencia media | 0,39 ms |
| Índice turbovec | 3.473.620 bytes |
| Float32 equivalente | 22.797.312 bytes (6,6×) |
| Sidecar metadatos JSONL | 6.380.688 bytes (gzip: 1.962.711) |
| 2-bit: recall@10 / índice | 0,8833 / 1.848.628 bytes |

Embeddings del piloto: hashing determinista ES/EN (unigramas + bigramas, pliegue de acentos, stopwords), sin modelo ni servicio externo. Es la línea base reproducible; un modelo real puede reemplazarla sin cambiar índice ni metadatos.

## Flujos

```mermaid
flowchart LR
  A[Catálogo CSV DOI] --> B[Embeddings hashing ES/EN]
  B --> C[IdMapIndex turbovec]
  A --> D[Sidecar JSONL id+DOI+tema]
  C --> E[Búsqueda + allowlist tema/idioma]
  D --> E
  E --> F[Resultados con DOI]
```

```mermaid
flowchart TD
  A[Uso real diario] --> B{¿Fricción?}
  B -- No --> A
  B -- Sí --> C[Registro en docs/FRICCIONES.md]
  C --> D[Reproducir mínimo]
  D --> E[Puerta: licencia, duplicados, CONTRIBUTING]
  E --> F[Issue primero; PR solo por invitación del maintainer]
```

```mermaid
flowchart LR
  A[Productor] --> B[Verificador distinto]
  B --> C{¿Prueba nombrada?}
  C -- Sí --> D[Completado]
  C -- No --> A
```

## Reglas

| Regla | Cómo se cumple |
|---|---|
| Sin prueba no hay completado | Piloto con recall, latencia y tamaños medidos |
| Productor ≠ verificador | Revisión independiente antes de publicar |
| Fork limpio, companion vivo | Fork para actualizaciones; companion para uso diario |
| Issue antes que PR | CONTRIBUTING upstream exige issue e invitación |
| Sin secretos en archivos | Solo metadatos públicos DOI |
| DOI único, fallo cerrado | Duplicado en catálogo detiene la carga, también si solo cambia mayúsculas (el id estable pasa a minúsculas) |
| Índices nunca a GitHub | `.gitignore` bloquea `*.tv`, `indices/`, sidecars y manifiesto; en el repo vive solo el código, los corpus privados quedan en la máquina |

Autor: **Lucas Mateo Tabares Franco**. Licencia MIT.

## Multi-corpus en todo (2026-12-12)

Orden de Lucas: implementarlo en todo, siempre. Un índice por corpus, nunca mezclados:

| Corpus | Privacidad | Documentos | Recall@10 | Latencia |
|---|---|---|---|---|
| libros (artículos DOI + catálogo) | público | 14.911 | 0,9333 | 0,56 ms |
| cerebro (reglas/metodología) | privado | 1.321 | 0,9000 | 0,26 ms |
| distrito Río Pijao–Morro Azul | privado | 1.082 | 0,8000 | 0,21 ms |
| GemBridge (reportes locales) | privado | 2.631 | 0,9333 | 0,38 ms |

Guardas: corpus privado vive solo en la máquina (directorio 0700) y `export_guard` rechaza publicarlo; columnas personales (nombre, documento, teléfono, correo) nunca se embeben ni se guardan; fragmentos con pinta de secreto se rechazan al ingerir; ids duplicados fallan cerrado. Los índices privados no se suben a GitHub: aquí vive solo el código.

## Issues upstream aplicados sin esperar al maintainer (v0.4.0)

Leídos los 26 issues abiertos de turbovec y aplicadas en nuestra capa
las mitigaciones útiles (`upstream_guards.py`, detalle en
[docs/ISSUES-UPSTREAM-APLICADOS.md](docs/ISSUES-UPSTREAM-APLICADOS.md)):
sidecar `metadata.jsonl.gz` solo ids+metadatos en streaming
(6.380.688 → 1.194.707 bytes en el catálogo real), solo bit_width 2/4,
dims de bloque débil rechazadas, búsqueda serializada por índice,
adds en chunks acotados y oversample 4× con rerank coseno exacto
(recall@10 de auditoría 1,0 en 5 consultas ES). 18/18 pruebas.

## Embeddings reales + recall + privacidad (v0.3.0, 2026-12-12)

Backend real local: `paraphrase-multilingual-MiniLM-L12-v2` (384d, ONNX vía
fastembed, extra `[real]`), inferencia 100 % local tras descarga única del
modelo; hashing ES/EN queda como línea base sin descarga. Búsqueda con
oversample ×4 + reranking coseno exacto: la cuantización solo preselecciona.

Benchmark muestra determinista catálogo (n=990, 8 consultas ES con sinónimos,
recall@10 vs exacto): hashing 0,9500 → 0,9875 con rerank; real 0,9625 →
**1,0000** con rerank, latencia 0,60 ms (consulta ya embebida en caché).
Costo honesto: embeber 990 docs con modelo real tomó ~177 s en esta VM
(1,5 CPU); caché por hash evita re-embeber al reconstruir. Top-1 semántico
en muestra rala fue mixto: no se declara superioridad semántica sin
evaluación etiquetada mayor.

Privacidad endurecida: corpus privado rechaza embedder externo (fail
closed), archivos del índice privado 0600 / directorio 0700, regex de
secretos ampliada (Bearer, JWT, Google, Slack, credenciales en URL) y
columnas personales ampliadas (celular, WhatsApp, propietario, titular,
NIT/RUT) nunca embebidas ni guardadas. Manifiesto registra embedder usado.

## Híbrido hashing + real (v0.5.0, 2026-12-12)

La evaluación etiquetada grande (14.842 artículos, 70 consultas ES)
mostró que ningún embedder gana en todo: el real gana en tema
(P@10 0,3958 vs 0,2625) y el hashing en entidad/nombre propio
(0,4174 vs 0,3739). `HybridIndex` fusiona ambos rankings con RRF de
pesos iguales y pool 400 por lado (cada lado sigue siendo turbovec
4-bit con oversample ×4 y rerank exacto):

| Sistema | P@10 todo | tema | entidad | MRR | top-1 |
|---|---|---|---|---|---|
| hashing solo | 0,3643 | 0,2625 | 0,4174 | 0,6009 | 0,4857 |
| real solo | 0,3814 | 0,3958 | 0,3739 | 0,5512 | 0,4571 |
| **híbrido RRF pool 400** | **0,5043** | **0,4250** | **0,5457** | **0,7566** | **0,6571** |
| techo RRF exacto | 0,5200 | 0,4375 | 0,5630 | 0,7563 | 0,6571 |

Pool más profundo ayuda (100 → 0,4729; 200 → 0,4914; 400 → 0,5043)
porque cada lado también preselecciona más hondo. Latencia con
consulta nueva: ~64 ms media (domina embeber la consulta con el
modelo real); con consulta cacheada ~4 ms. La caché de embeddings
del modelo real ahora puede persistir a disco (`disk_cache=`):
identidad de modelo verificada, solo hash→vector, 0600, y
reconstruir el híbrido del catálogo baja de ~23 min a ~7 s.
Corpus privado sigue rechazando embedder externo en ambos lados.

---

*Cierre (revisión 2026-12-13): activo y en mantenimiento por la casa. Uso: seguir Flujos y Reglas; los corpus privados se indexan solo en local y nunca se mezclan entre sí. Sin claves, tokens ni datos privados en este README; los secretos viven fuera del repositorio, en el almacén seguro. Autor: Lucas Mateo Tabares Franco.*

## Crédito de origen

Gracias a **RyanCodrai** y a los contribuidores de [turbovec](https://github.com/RyanCodrai/turbovec), proyecto bajo licencia MIT, para el que este companion aporta uso diario y mejoras propias.

## Chase lleva este companion dentro (2026-12-15)

Chase, el agente liviano en Go de Lucas Mateo Tabares Franco, integra la tecnología turbovec y las mejoras de este companion en su memoria híbrida (índice cuantizado 4-bit/2-bit, oversample ×4 + rerank exacto, BM25 + semántico con RRF, 0 tokens), reimplementadas en Go puro para su binario único. Detalle: [docs/CHASE.md](docs/CHASE.md).

<!-- donaciones-lucas-mateo -->
## Apoya este proyecto

Este proyecto es gratuito y de código abierto bajo su licencia, y seguirá siéndolo. Si te resulta útil y quieres apoyar el trabajo de Lucas Mateo Tabares Franco, puedes hacer una donación voluntaria. Donar no es requisito para usarlo, no compra funciones ni soporte, y no cambia la licencia.

- **Binance Pay ID (UID de Binance):** `73300140`

<details>
<summary>Donación con criptomonedas</summary>

- **USDT (red BEP20 / BNB Smart Chain):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (red Bitcoin):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (red Tron / TRC20; depósito mínimo >0,99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Usa únicamente la red indicada para cada activo; enviar por otra red puede causar la pérdida de los fondos.
</details>
