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

## 2026-12-12 — Guardas desde issues abiertos upstream (revisión casa)

Revisión de los issues abiertos de RyanCodrai/turbovec contra este
companion (informe casa 2026-12-12). Aplicado aquí, con prueba:

- **#561 / #543 / #568 — `bit_width` validado:** solo 2 o 4. El 3-bit se
  guarda en campos de 4-bit (mismo tamaño, peor recall), un ancho inválido
  llega a una ruta de búsqueda con riesgo reportado de división por cero,
  y 1-bit no existe upstream. `validate_index_params` falla cerrado antes
  de construir el índice en `CatalogIndex` y `CorpusIndex`.

Registrado como regla operativa, sin código nuevo:

- **#569 / #336 — concurrencia:** no lanzar `search()` concurrente tras
  `prepare()` en la ruta 4-bit (deadlock reportado en 1.1.2) ni asumir
  que más hilos del llamador escalan (el techo es rayon). Este companion
  busca en un solo hilo y no llama `prepare()`: se mantiene así.
- **#571 — memoria en `add()` masivo:** un `add` grande retiene memoria
  por índice; a escala catálogo (14.842) no dolió en el piloto, pero al
  crecer se construye por tandas o en proceso aparte.
- **#309 / #310 — recall en datos dispersos:** evitar dims de bloque
  débil (8·impar / 16·impar); el 384 de la casa (bloque 128) es seguro.
  Los embeddings hashing son dispersos: el recall se audita contra
  búsqueda exacta (`audit`) antes de fiarse, no por el claim del README.
- **#425 / #427 — sidecar:** ya cumplido en diseño (solo id + metadatos,
  nunca texto completo); gzip medido en el piloto si el tamaño duele.
