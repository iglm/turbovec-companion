# Protocolo de sonda para cambios de índice y ranking

Ideas cosechadas de google-research/harness2 (Apache 2.0); textos y
método propios, sin instalar ni ejecutar código ajeno.

Un cambio de embedding, híbrido o ranking no se adopta por intuición:
se propone con hipótesis y métrica (por ejemplo P@10 sobre el mismo
conjunto de consultas), se prueba contra la línea base vigente en el
mismo corpus separado, y solo se compone si supera la base con
evidencia registrada y verificador distinto.

- Presupuesto de sondas: S=1, M=3, L=5 corridas según el tamaño del
  cambio; cada corrida cuesta cómputo y se anota su costo.
- Los corpus privados y sus índices nunca salen a GitHub durante una
  sonda; la evidencia pública son conteos y métricas, no datos.
- Lección registrada por sonda: métrica antes/después, corpus,
  veredicto compuesta o descartada. Sin evidencia no hay lección.
