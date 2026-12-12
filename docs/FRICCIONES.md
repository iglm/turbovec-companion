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
ISSUES-UPSTREAM-APLICADOS.md. 14/14 pruebas, recall@10 auditoría 1,0.

## 2026-12-12 — embeddings reales
- fastembed/HF: el `NO_PROXY` del entorno rompe httpx (`Invalid port ':1]'`);
  descargar modelo con `NO_PROXY= no_proxy=`. Fricción de entorno, no upstream.
- Re-embeber al reconstruir índices: resuelto con caché por hash en companion.
- Reranking exacto con oversample ×4 sube recall@10 a 1,0000 (real, n=990).
