# Uso de turbovec: búsqueda semántica local con fork + companion

turbovec es un índice vectorial local (Rust, bindings Python, MIT)
para buscar embeddings comprimidos a 2 o 4 bits por dimensión sin
mandar los datos a un servicio externo. Con ejemplo de finca: si
tienes miles de fichas en una bodega, turbovec es el índice rápido
de la puerta para encontrar fichas parecidas sin abrir caja por caja.
No consigue documentos nuevos; busca dentro de lo que ya guardas.

## Estrategia fork + companion

- El fork es el espejo limpio del proyecto original, para recibir
  actualizaciones y preparar parches que vuelven como pull request.
- El companion propio es el que se usa a diario, porque tiene las
  mejoras de la casa: metadatos con DOI, filtros por tema e idioma,
  índices separados por corpus, guardas de privacidad, embeddings
  reales locales, reranking exacto tras preselección cuantizada y
  auditoría de recall contra búsqueda exacta.
- Cada domingo por la noche se revisan los forks con companion para
  no quedarse atrás: actualizar, integrar lo útil, verificar pruebas.

## Uso

Un índice por corpus, nunca mezclados: catálogo de libros y
artículos con DOI, reglas y metodología de un cerebro de agentes,
registros de campo de un distrito agrícola y reportes de trabajo.
Resultados medidos en un catálogo real de 14.842 artículos:
recall@10 de 0,9667 frente a búsqueda exacta, latencia media de
0,39 ms e índice de 3,47 MB frente a 22,80 MB en float32. Con
embeddings reales locales y reranking exacto, una muestra
determinista alcanzó recall@10 de 1,0000.

```python
from turbovec_companion.catalog import load_catalog, CatalogIndex
rows = load_catalog("articulos.csv")
idx = CatalogIndex(rows, dim=384, bit_width=4)  # solo 2 o 4 bits
idx.search("ácidos húmicos en café", k=10, tema="cafe")
idx.audit(["sigatoka negra en plátano"])
```

## Reglas

| Regla | Cómo se cumple |
|---|---|
| Sin prueba no hay completado | Recall, latencia y tamaños medidos contra búsqueda exacta |
| Productor ≠ verificador | Revisión independiente antes de publicar |
| Fork limpio, companion vivo | Fork para actualizaciones; companion para uso diario |
| Issue antes que PR | Se respeta el CONTRIBUTING de cada upstream |
| Privacidad por diseño | Corpus privados solo locales, sin datos personales embebidos |
| Sin secretos en archivos | Solo metadatos públicos en lo que se publica |

Autor: **Lucas Mateo Tabares Franco**. Licencia MIT.
