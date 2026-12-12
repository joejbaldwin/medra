# Incertidumbre, significación y errores

`python -m eval.stats`, 2026-12-12, commit 1033f1c. La unidad de remuestreo es la traza: bootstrap pareado (10000 remuestreos) para el intervalo del 95 % y prueba de permutación pareada (intercambio de las dos predicciones dentro de cada traza) para el valor p. Holm dentro de cada familia.

## Tipo de paso: Test (61 trazas), 1104 pasos

| Comparación | Métrica | A | B | A − B | IC 95 % | p |
|---|---|---|---|---|---|---|
| Clasificador − regla | accuracy | 0,68 | 0,32 | 0,36 | [0,33, 0,40] | < 0,001 |
| Clasificador − regla | macro_f1 | 0,62 | 0,29 | 0,33 | [0,30, 0,37] | < 0,001 |
| Clasificador − regla | f1_planning | 0,74 | 0,26 | 0,48 | [0,40, 0,57] | < 0,001 |
| Clasificador − regla | f1_development | 0,64 | 0,32 | 0,32 | [0,26, 0,38] | < 0,001 |
| Clasificador − regla | f1_verification | 0,75 | 0,23 | 0,51 | [0,44, 0,59] | < 0,001 |
| Clasificador − regla | f1_backtrack | 0,31 | 0,20 | 0,11 | [-0,01, 0,23] | 0,029 |
| Clasificador − regla | f1_alternative | 0,51 | 0,16 | 0,34 | [0,24, 0,43] | < 0,001 |
| Clasificador − regla | f1_conclusion | 0,78 | 0,54 | 0,24 | [0,18, 0,30] | < 0,001 |
| Clasificador − «desarrollo» | accuracy | 0,68 | 0,19 | 0,49 | [0,45, 0,54] | < 0,001 |
| Clasificador − «desarrollo» | macro_f1 | 0,62 | 0,05 | 0,57 | [0,53, 0,60] | < 0,001 |
| Regla − «desarrollo» | accuracy | 0,32 | 0,19 | 0,13 | [0,09, 0,17] | < 0,001 |
| Regla − «desarrollo» | macro_f1 | 0,29 | 0,05 | 0,23 | [0,19, 0,28] | < 0,001 |

Exactitud por traza, clasificador frente a regla: mejor en 60, igual en 1, peor en 0.

## Tipo de paso: Validación cruzada (302 trazas), 5441 pasos

| Comparación | Métrica | A | B | A − B | IC 95 % | p |
|---|---|---|---|---|---|---|
| Clasificador − regla | accuracy | 0,71 | 0,35 | 0,36 | [0,35, 0,38] | < 0,001 |
| Clasificador − regla | macro_f1 | 0,66 | 0,31 | 0,36 | [0,34, 0,38] | < 0,001 |
| Clasificador − regla | f1_planning | 0,77 | 0,19 | 0,58 | [0,53, 0,62] | < 0,001 |
| Clasificador − regla | f1_development | 0,64 | 0,34 | 0,30 | [0,27, 0,32] | < 0,001 |
| Clasificador − regla | f1_verification | 0,76 | 0,30 | 0,46 | [0,42, 0,49] | < 0,001 |
| Clasificador − regla | f1_backtrack | 0,43 | 0,21 | 0,21 | [0,16, 0,26] | < 0,001 |
| Clasificador − regla | f1_alternative | 0,57 | 0,19 | 0,37 | [0,33, 0,42] | < 0,001 |
| Clasificador − regla | f1_conclusion | 0,83 | 0,60 | 0,23 | [0,20, 0,27] | < 0,001 |
| Clasificador − «desarrollo» | accuracy | 0,71 | 0,18 | 0,53 | [0,51, 0,55] | < 0,001 |
| Clasificador − «desarrollo» | macro_f1 | 0,66 | 0,05 | 0,61 | [0,60, 0,63] | < 0,001 |
| Regla − «desarrollo» | accuracy | 0,35 | 0,18 | 0,17 | [0,15, 0,19] | < 0,001 |
| Regla − «desarrollo» | macro_f1 | 0,31 | 0,05 | 0,26 | [0,23, 0,28] | < 0,001 |

Exactitud por traza, clasificador frente a regla: mejor en 300, igual en 1, peor en 1.

## Matriz de confusión (validación cruzada, 302 trazas; filas = referencia)

| | planificación | desarrollo | verificación | corrección | alternativa | conclusión | Cobertura |
|---|---|---|---|---|---|---|---|
| planificación | 400 | 44 | 12 | 1 | 39 | 28 | 0,76 |
| desarrollo | 26 | 698 | 89 | 22 | 90 | 56 | 0,71 |
| verificación | 21 | 202 | 1233 | 74 | 205 | 20 | 0,70 |
| corrección | 1 | 24 | 24 | 77 | 16 | 2 | 0,53 |
| alternativa | 38 | 117 | 90 | 29 | 469 | 15 | 0,62 |
| conclusión | 35 | 118 | 39 | 13 | 80 | 994 | 0,78 |

## Cobertura según el marcador que abre el paso (validación cruzada)

| Tipo | Marcador del mismo tipo (n, cobertura) | De otro tipo | Sin marcador | Mediana de frases por paso |
|---|---|---|---|---|
| planificación | 77, 0,79 | 48, 0,50 | 399, 0,79 | 7 |
| desarrollo | 0, — | 262, 0,66 | 719, 0,73 | 9 |
| verificación | 319, 0,98 | 525, 0,70 | 911, 0,61 | 9 |
| corrección | 78, 0,83 | 12, 0,25 | 54, 0,17 | 7 |
| alternativa | 89, 0,94 | 120, 0,33 | 549, 0,63 | 7 |
| conclusión | 622, 0,96 | 44, 0,25 | 613, 0,63 | 3 |

## Según la longitud del paso (validación cruzada)

| Frases | Pasos | Exactitud | Cobertura corrección | Cobertura alternativa |
|---|---|---|---|---|
| 1-2 | 805 | 0,82 | 0,62 | 0,70 |
| 3-5 | 1204 | 0,68 | 0,60 | 0,65 |
| 6-10 | 1720 | 0,68 | 0,56 | 0,62 |
| 11+ | 1712 | 0,72 | 0,39 | 0,56 |

## Segmentación: MeDRA (párrafos + mín. 8) frente a cada método, 11 trazas de prueba

| B | Métrica | MeDRA | B | MeDRA − B | IC 95 % | p exacto | p Holm | MeDRA mejor / igual / peor |
|---|---|---|---|---|---|---|---|---|
| cohesion | windowdiff | 0,297 | 0,510 | -0,213 | [-0,257, -0,171] | < 0,001 | 0,007 | 11 / 0 / 0 |
| tuned | windowdiff | 0,297 | 0,320 | -0,023 | [-0,046, -0,004] | 0,125 | 0,250 | 4 / 7 / 0 |
| paragraphs | windowdiff | 0,297 | 0,369 | -0,072 | [-0,165, 0,007] | 0,162 | 0,250 | 7 / 1 / 3 |
| texttiling | windowdiff | 0,297 | 0,618 | -0,321 | [-0,398, -0,249] | < 0,001 | 0,007 | 11 / 0 / 0 |
| markers | windowdiff | 0,297 | 0,550 | -0,253 | [-0,338, -0,177] | < 0,001 | 0,007 | 11 / 0 / 0 |
| fixed | windowdiff | 0,297 | 0,527 | -0,230 | [-0,314, -0,139] | 0,003 | 0,009 | 10 / 0 / 1 |
| tuned_vs_cohesion | windowdiff | 0,320 | 0,510 | -0,190 | [-0,242, -0,139] | < 0,001 | 0,007 | 11 / 0 / 0 |
| cohesion | pk | 0,280 | 0,447 | -0,167 | [-0,214, -0,117] | 0,002 | 0,012 | 10 / 1 / 0 |
| tuned | pk | 0,280 | 0,304 | -0,025 | [-0,049, -0,005] | 0,125 | 0,250 | 4 / 7 / 0 |
| paragraphs | pk | 0,280 | 0,269 | 0,010 | [-0,026, 0,047] | 0,604 | 0,604 | 3 / 0 / 8 |
| texttiling | pk | 0,280 | 0,529 | -0,249 | [-0,316, -0,182] | < 0,001 | 0,007 | 11 / 0 / 0 |
| markers | pk | 0,280 | 0,434 | -0,155 | [-0,212, -0,088] | 0,004 | 0,020 | 10 / 0 / 1 |
| fixed | pk | 0,280 | 0,517 | -0,238 | [-0,324, -0,143] | 0,004 | 0,020 | 9 / 1 / 1 |
| tuned_vs_cohesion | pk | 0,304 | 0,447 | -0,143 | [-0,201, -0,080] | 0,004 | 0,020 | 10 / 0 / 1 |

(Pk y WindowDiff: menor es mejor, así que «MeDRA mejor» cuenta las trazas con diferencia negativa. La fila tuned_vs_cohesion compara el segmentador de cohesión ajustado con el sin ajustar.)

## Conceptos y temas (30 trazas)

| Comparación | A | B | A − B | IC 95 % | p | p Holm |
|---|---|---|---|---|---|---|
| concepts_f1 | 0,39 | 0,39 | -0,00 | [-0,02, 0,02] | 0,813 | 1,000 |
| concepts_lenient_f1 | 0,54 | 0,58 | -0,04 | [-0,06, -0,02] | 0,002 | 0,006 |
| topics_f1 | 0,61 | 0,61 | -0,00 | [-0,05, 0,04] | 0,881 | 1,000 |
| topics_coverage | 0,85 | 0,77 | 0,08 | [0,05, 0,11] | < 0,001 | < 0,001 |

## Longitud de la traza

Tipo de paso (validación cruzada, 302 trazas de 40 a 512 frases): Spearman entre frases y exactitud por traza ρ = -0,40 (p < 0,001); regla ρ = -0,19 (p 0,001).

- cortas: 102 trazas de 40 a 116 frases, exactitud 0,78
- medias: 99 trazas de 117 a 186 frases, exactitud 0,76
- largas: 101 trazas de 189 a 512 frases, exactitud 0,65

Segmentación (MeDRA, 30 trazas): Spearman entre frases y WindowDiff ρ = 0,03 (p 0,855).

## Localizar pasos de principio a fin (61 trazas de prueba, 10477 frases, 1104 pasos anotados; el panel muestra 902 tramos)

| Qué se busca | Anotados | Encontrados | Cobertura (IC 95 %) | Mostrados | Correctos | Precisión (IC 95 %) | Texto que hay que leer |
|---|---|---|---|---|---|---|---|
| planificación | 109 | 75 | 0,69 [0,62, 0,77] | 90 | 69 | 0,77 [0,68, 0,86] | 11 % |
| desarrollo | 207 | 107 | 0,52 [0,45, 0,58] | 267 | 107 | 0,40 [0,34, 0,47] | 32 % |
| verificación | 355 | 191 | 0,54 [0,47, 0,60] | 274 | 177 | 0,65 [0,58, 0,71] | 31 % |
| corrección | 29 | 2 | 0,07 [0,00, 0,17] | 21 | 2 | 0,10 [0,00, 0,25] | 3 % |
| alternativa | 146 | 54 | 0,37 [0,27, 0,47] | 119 | 47 | 0,39 [0,29, 0,50] | 14 % |
| conclusión | 258 | 77 | 0,30 [0,25, 0,36] | 131 | 76 | 0,58 [0,50, 0,67] | 10 % |
| Cambios de estrategia (panel) | 175 | 62 | 0,35 [0,27, 0,44] | 140 | 56 | 0,40 [0,30, 0,50] | 16 % |
| Todos los pasos, con su tipo | 1104 | 506 | 0,46 [0,43, 0,48] | 902 | 478 | 0,53 [0,49, 0,57] | 100 % |
| Cambios de estrategia (buscar marcadores) | 175 | 56 | 0,32 [0,23, 0,42] | 580 | 66 | 0,11 [0,08, 0,15] | 6 % |

## Variantes de la segmentación del panel (mismas trazas y mismo clasificador)

| Tramos | Tramos mostrados | Todos los pasos: cobertura | Precisión | Cambios de estrategia: cobertura | Precisión | Texto que hay que leer | Corrección: encontrados / anotados | Conclusión: cobertura |
|---|---|---|---|---|---|---|---|---|
| Párrafos + mín. 8 (el panel) | 902 | 0,46 | 0,53 | 0,35 | 0,40 | 16 % | 2 / 29 | 0,30 |
| Cada párrafo | 2520 | 0,54 | 0,24 | 0,47 | 0,13 | 23 % | 5 / 29 | 0,51 |
| Párrafos + mín. 8, con los giros marcados | 1231 | 0,47 | 0,40 | 0,47 | 0,17 | 24 % | 6 / 29 | 0,30 |
| Fronteras de la referencia | 1104 | 0,68 | 0,68 | 0,58 | 0,48 | 15 % | 10 / 29 | 0,72 |

Giros marcados frente al panel sin ellos (bootstrap pareado por traza, IC 95 %): cambios de estrategia: cobertura +0,11 [0,06, 0,18], precisión -0,23 [-0,32, -0,16]; corrección: cobertura +0,14 [0,00, 0,29], precisión -0,05 [-0,16, 0,03]; alternativa: cobertura +0,08 [0,03, 0,15], precisión -0,22 [-0,31, -0,14].

Longitud dentro de cada fuente (validación cruzada): deepseek: 144 trazas, mediana 177 frases, exactitud 0,66, ρ = -0,28 (p < 0,001); openthoughts: 158 trazas, mediana 127 frases, exactitud 0,80, ρ = -0,32 (p < 0,001).
