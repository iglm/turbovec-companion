# Issues upstream leídos y aplicados en el companion (2026-12-12)

Orden de Lucas: leer las propuestas de turbovec y aplicar en nuestro
companion las útiles sin esperar a que el maintainer apruebe o actualice.
Leídos los 26 issues abiertos (API GitHub, 2026-12-12). Regla: lo que
pertenece a nuestra capa se aplica ya con prueba; lo que es núcleo Rust
queda registrado y se vigila los domingos; nada se copia de código ajeno.

## Aplicado ya en el companion (v0.4.0, `upstream_guards.py`)

| Issue | Qué dice | Qué aplicamos |
|---|---|---|
| #425 | Sidecar JSON 5,5× el índice, save pico 2× | Sidecar `metadata.jsonl.gz` en streaming, sin materializar el payload |
| #427 | Integraciones no deben guardar el texto | Sidecar solo ids + metadatos de exhibición; sin texto ni palabras clave |
| #572 | Nuestro dato real: sidecar 1,84× a 15k docs | Mismo arreglo; medido abajo |
| #561 | bit_width=3 ocupa como 4 y rinde peor | Solo se acepta 2 o 4; 3 falla cerrado con explicación |
| #568 | ¿Soporte 1-bit? | No existe; 1 falla cerrado diciendo lo soportado |
| #543 | bits inválido puede dividir por cero en Rust | Bits inválidos nunca llegan al núcleo: validación previa |
| #309 | Recall cae en dims de bloque débil con datos dispersos | Dim con bloque <64 se rechaza; 256/384/512 pasan |
| #569 | Búsqueda concurrente puede deadlock en ruta 4-bit | Búsqueda serializada por índice con lock |
| #336 | Techo de concurrencia del pool rayon | Mismo lock: no fingimos paralelismo que el pool no da |
| #571 | add() masivo retiene buffers de scratch | Adds en chunks acotados de 1.024 filas |
| #332 | LUT de consulta pierde 1,5–3,5 pp de recall | Oversample 4× + rerank coseno exacto (catálogo y corpus) |
| #310 | TQ pierde contra FAISS en bimodal/one-hot | Mismo rerank exacto; embeddings reales locales disponibles |
| #370 | Claim de recall no es universal | Auditoría recall contra exacto en cada corpus; no se promete universal |
| #547 | API de partes para persistir/reconstruir | Manifiesto con bit_width, formato y sha256 de índice y sidecar |

Medido en datos reales (14.842 artículos, dim 384, 4-bit): sidecar
6.380.688 B → **1.194.707 B** gzip ids+metadatos (−81 %; de 1,84× el
índice a 0,34×); recall@10 de auditoría 0,9667 → **1,0** con rerank
exacto (5 consultas agronómicas ES); 18/18 pruebas.

## Registrado, no aplicable en nuestra capa (núcleo upstream)

| Issue | Por qué no se aplica aquí |
|---|---|
| #570 k-means determinista IVF | No usamos IVF; corpus de la casa no lo necesita aún |
| #567 benchmarks MedCPT/bge-small | Nuestro benchmark es el catálogo real ES; ya auditado |
| #546/#545 pack::repack público/paralelo | API interna Rust; sync/load nos basta |
| #541 extensión SQLite | No usamos SQLite para vectores; sidecar gzip cubre |
| #463/#421 mutantes que sobreviven | Calidad de tests del núcleo; nuestras guardas tienen pruebas propias |
| #439 target-cpu x86-64-v2 | Build del wheel upstream; no compilamos Rust |
| #351 crate Rust downstream | Consumimos el binding Python |
| #282 CI AVX-512 | CI upstream; la nuestra corre Python 3.11/3.12 |
| #182 servidor gRPC | No exponemos servidor; búsqueda local en proceso |
| #112 comparación pgvector/FAISS | Ya decidimos con piloto propio; rerank exacto cubre el riesgo |

Si el maintainer invita a PR (issue #572 nuestro), el parche upstream
sale del fork limpio con prueba y verificador distinto, como manda el
método. Mientras tanto el companion no espera a nadie.
