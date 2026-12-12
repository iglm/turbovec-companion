# Registro de fricciones — uso real turbovec

Método de la casa: uso real → fricción registrada → reproducción mínima →
puerta (licencia, duplicados, CONTRIBUTING el mismo día) → issue primero
(el CONTRIBUTING de turbovec exige issue e invitación antes de PR) →
parche mínimo con prueba en el fork → verificador distinto → PR sin insistir.

## 2026-12-12 — Piloto catálogo 14.842 artículos

Lo que funcionó: recall@10 0,9667 a 4-bit, latencia 0,39 ms, índice
3,47 MB frente a 22,80 MB float32, allowlist por tema/idioma correcto,
errores de borde claros (NaN, duplicados, dim, dtype, allowlist vacío).

Fricciones reales:

1. **El sidecar de metadatos supera al índice.** JSONL con
   id+título+DOI+tema+idioma = 6.380.688 bytes frente a 3.473.620 del
   índice (1,84×). Gzip lo baja a 1.962.711. Relacionado con los issues
   abiertos #425 y #427; nuestro dato aporta un caso real no-framework.
2. **Overhead fijo de archivo no documentado.** A dim=384, 4-bit:
   n=10 → 451.156 bytes; n=100 → 470.740; n=1.000 → 653.524;
   n=10.000 → 248,8 bytes/vector frente a 192 teóricos. Para índices
   pequeños el tamaño sorprende; no hay API ni nota en README que lo
   anticipe. A escala catálogo (14.842) es irrelevante: 234 bytes/vector.
3. **Mensaje de carga corrupta duplica la ruta:**
   `OSError: <ruta> is not a turbovec index.: <ruta>`. Menor, cosmético.

Sin fricción en: búsqueda k>n, índice vacío, remove inexistente (False),
sync/load roundtrip, filtro allowlist con duplicados.

## 2026-12-12 — Issues upstream aplicados en el companion

Sin esperar al maintainer: sidecar gzip ids+metadatos (#425/#427/#572,
6.380.688 → 1.194.707 B), bit_width solo 2/4 (#561/#568/#543), dim de
bloque débil rechazada (#309), búsqueda serializada (#569/#336), adds
en chunks (#571), oversample+rerank exacto (#332/#310/#370) y
manifiesto con sha256 (#547). Detalle y descartes justificados en
ISSUES-UPSTREAM-APLICADOS.md. 18/18 pruebas, recall@10 auditoría 1,0.

## 2026-12-12 — embeddings reales
- fastembed/HF: el `NO_PROXY` del entorno rompe httpx (`Invalid port ':1]'`);
  descargar modelo con `NO_PROXY= no_proxy=`. Fricción de entorno, no upstream.
- Re-embeber al reconstruir índices: resuelto con caché por hash en companion.
- Reranking exacto con oversample ×4 sube recall@10 a 1,0000 (real, n=990).

## 2026-12-12 — Reconciliación v0.4 local ↔ GitHub

Al comparar el árbol local con el remoto (blob a blob) apareció la
sincronización a medias: `corpora.py`, `__init__.py`, pruebas y README
de v0.4 ya estaban en GitHub, pero `upstream_guards.py` y
`docs/ISSUES-UPSTREAM-APLICADOS.md` solo existían en local y
`catalog.py` remoto era la versión intermedia; resultado: CI en rojo
por importar un módulo ausente. `docs/USO.md` existía solo en remoto
y se preservó tal cual al bajarlo a local. Reconciliación en orden
seguro (primero el módulo que falta, después `catalog.py`) con
relectura blob a blob al cerrar; ningún índice ni dato privado subió.

Dos fricciones más reproducidas en la misma pasada, corregidas con
prueba nombrada (18/18):

1. **DOI duplicado por mayúsculas.** `stable_id` pasa el DOI a
   minúsculas, pero `load_catalog` comparaba el DOI crudo: `10.1/X` y
   `10.1/x` entraban como dos filas con el mismo id y `by_id` se
   quedaba con una en silencio. Ahora la comparación es en minúsculas
   y `CatalogIndex` también rechaza ids duplicados y catálogo vacío,
   como ya hacía `CorpusIndex`.
2. **Sin `.gitignore`.** Nada impedía que un `git add -A` descuidado
   en una copia de trabajo subiera `index.tv`, el sidecar o el
   manifiesto de un corpus privado. `.gitignore` bloquea `*.tv`,
   `indices/`, `metadata.jsonl(.gz)`, `manifest.json` y `.env`, con
   prueba que exige esos patrones.

## 2026-12-12 — Híbrido hashing+real y caché persistente

Fricción: la evaluación etiquetada dejó dos ganadores parciales
(real en tema, hashing en entidad) y la caché del modelo real vivía
solo en memoria: cada proceso nuevo re-embebía el catálogo
(~23 min medidos en esta VM para 14.842 docs).

Resuelto en companion v0.5.0: `HybridIndex` con fusión RRF pesos
iguales y pool 400 (P@10 0,5043 vs 0,3814 real / 0,3643 hashing;
techo exacto 0,5200) y `disk_cache` persistente con identidad de
modelo, validación finitud/forma antes de persistir, tmp seguro
0600 y guardado solo por lotes (las consultas sueltas no reescriben
ni se persisten). Reconstrucción desde caché: ~7 s. Verificador
distinto en frío aprobó con observaciones; sus tres hallazgos
serios (caché sin identidad de modelo, envenenamiento por NaN,
`*.npz` fuera del `.gitignore`) quedaron corregidos con prueba.
