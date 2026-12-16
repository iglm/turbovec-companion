# El companion dentro de Chase

Desde 2026-12-15, [Chase](https://github.com/iglm/chase) —el agente
liviano en Go de **Lucas Mateo Tabares Franco**— integra la
tecnología de turbovec y las mejoras de este companion en su
memoria, reimplementadas en Go puro (stdlib) para no romper su
binario único de Windows/macOS/Linux/Android/Termux:

- `internal/semsearch/turbovec.go`: índice cuantizado 4-bit/2-bit
  con IdMap, guardas upstream del companion (#561/#543/#568 solo
  2/4-bit, #309 dims de bloque débil rechazadas, #569/#336 búsqueda
  serializada, #571 adds en chunks), oversample ×4 + rerank exacto,
  allowlist, persistencia con SHA-256 y auditoría de recall.
- `internal/memory`: memoria del cerebro híbrida BM25 + semántico
  con fusión RRF, como el híbrido medido aquí (P@10 0,5043 contra
  0,3814/0,3643 de cada lado solo), secretos nunca embebidos y
  corpus privado sin embedder externo, a 0 tokens.
- La biblioteca de primera carpeta ya usaba el hashing de
  conceptos y la fusión RRF de este companion.

Este repo sigue siendo el companion vivo en Python sobre turbovec
upstream para corpus grandes (catálogo DOI, cerebro, distrito en
privado, GemBridge); Chase lleva la misma idea dentro del binario
para escala personal. Documentación en Chase:
`docs/turbovec-companion.md` / `.en.md`.
