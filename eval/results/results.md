# Resultados de la evaluación de MeDRA

Generado con `python -m eval.run` el 2026-12-04, commit 051679c (+ cambios sin commit). Anotaciones: 30 (30 corregidas). Trazas en inglés: 22 de DeepSeek y 8 de OpenThoughts (DeepSeek-R1).

Referencia: 13.9 tramos por traza, 9.4 frases por tramo de media. Tamaño fijo = 10 frases (media de la referencia en dev).

## Segmentación (todas las trazas)

| Método | Pk ↓ | WindowDiff ↓ | Precisión | Cobertura | F1 (±1 frase) | Tramos/traza |
|---|---|---|---|---|---|---|
| Tamaño fijo | 0.497 | 0.509 | 0.29 | 0.25 | 0.26 | 13.7 |
| Solo párrafos | 0.269 | 0.380 | 0.54 | 0.84 | 0.62 | 26.0 |
| Solo marcadores | 0.446 | 0.542 | 0.30 | 0.38 | 0.26 | 19.1 |
| TextTiling | 0.534 | 0.668 | 0.32 | 0.74 | 0.44 | 33.5 |
| Cohesión + marcadores (sin ajustar) | 0.463 | 0.539 | 0.38 | 0.62 | 0.45 | 22.8 |

### Solo DeepSeek (22 trazas)

| Método | Pk ↓ | WindowDiff ↓ | Precisión | Cobertura | F1 (±1 frase) | Tramos/traza |
|---|---|---|---|---|---|---|
| Tamaño fijo | 0.518 | 0.530 | 0.23 | 0.22 | 0.22 | 14.4 |
| Solo párrafos | 0.217 | 0.308 | 0.60 | 0.82 | 0.67 | 21.5 |
| Solo marcadores | 0.445 | 0.479 | 0.31 | 0.20 | 0.21 | 9.3 |
| TextTiling | 0.534 | 0.674 | 0.32 | 0.75 | 0.44 | 35.7 |
| Cohesión + marcadores (sin ajustar) | 0.458 | 0.523 | 0.38 | 0.55 | 0.43 | 21.3 |

### Solo OpenThoughts (8 trazas)

| Método | Pk ↓ | WindowDiff ↓ | Precisión | Cobertura | F1 (±1 frase) | Tramos/traza |
|---|---|---|---|---|---|---|
| Tamaño fijo | 0.439 | 0.454 | 0.44 | 0.35 | 0.39 | 11.8 |
| Solo párrafos | 0.410 | 0.578 | 0.41 | 0.88 | 0.50 | 38.2 |
| Solo marcadores | 0.449 | 0.717 | 0.26 | 0.87 | 0.39 | 46.1 |
| TextTiling | 0.535 | 0.652 | 0.33 | 0.71 | 0.44 | 27.5 |
| Cohesión + marcadores (sin ajustar) | 0.475 | 0.585 | 0.39 | 0.83 | 0.52 | 26.8 |

## Segmentación en test (11 trazas)

Parámetros ajustados en dev con `python -m eval.tune`: `{'window': 2, 'climb': 3, 'marker_scale': 1.0, 'paragraph_weight': 2.0, 'threshold': 1.8, 'min_sentences': 8}`.

«Párrafos + mín.»: un corte en cada línea en blanco, descartando los que quedan a menos de 8 frases del anterior (mínimo elegido en dev). Es la ablación del segmentador ajustado: la misma regla sin cohesión ni marcadores.

| Método | Pk ↓ | WindowDiff ↓ | Precisión | Cobertura | F1 (±1 frase) | Tramos/traza |
|---|---|---|---|---|---|---|
| Tamaño fijo | 0.517 | 0.527 | 0.27 | 0.22 | 0.24 | 12.5 |
| Solo párrafos | 0.269 | 0.369 | 0.60 | 0.81 | 0.64 | 26.5 |
| Solo marcadores | 0.434 | 0.550 | 0.36 | 0.38 | 0.26 | 22.0 |
| TextTiling | 0.529 | 0.618 | 0.34 | 0.70 | 0.45 | 29.9 |
| Cohesión + marcadores (sin ajustar) | 0.447 | 0.510 | 0.42 | 0.62 | 0.48 | 22.4 |
| Párrafos + mín. 8 frases (MeDRA) | 0.280 | 0.297 | 0.76 | 0.49 | 0.59 | 10.7 |
| Cohesión + marcadores (ajustado) | 0.304 | 0.320 | 0.69 | 0.45 | 0.54 | 10.6 |

### Test, solo DeepSeek (8 trazas)

| Método | Pk ↓ | WindowDiff ↓ | Precisión | Cobertura | F1 (±1 frase) | Tramos/traza |
|---|---|---|---|---|---|---|
| Tamaño fijo | 0.531 | 0.537 | 0.25 | 0.19 | 0.22 | 11.8 |
| Solo párrafos | 0.209 | 0.278 | 0.67 | 0.80 | 0.70 | 19.5 |
| Solo marcadores | 0.437 | 0.470 | 0.42 | 0.20 | 0.23 | 7.0 |
| TextTiling | 0.531 | 0.618 | 0.37 | 0.76 | 0.49 | 29.2 |
| Cohesión + marcadores (sin ajustar) | 0.445 | 0.487 | 0.44 | 0.56 | 0.48 | 18.4 |
| Párrafos + mín. 8 frases (MeDRA) | 0.242 | 0.259 | 0.81 | 0.51 | 0.62 | 9.8 |
| Cohesión + marcadores (ajustado) | 0.257 | 0.272 | 0.78 | 0.49 | 0.59 | 9.6 |

### Test, solo OpenThoughts (3 trazas)

| Método | Pk ↓ | WindowDiff ↓ | Precisión | Cobertura | F1 (±1 frase) | Tramos/traza |
|---|---|---|---|---|---|---|
| Tamaño fijo | 0.479 | 0.500 | 0.30 | 0.28 | 0.29 | 14.7 |
| Solo párrafos | 0.429 | 0.614 | 0.42 | 0.81 | 0.47 | 45.0 |
| Solo marcadores | 0.428 | 0.765 | 0.21 | 0.87 | 0.34 | 62.0 |
| TextTiling | 0.523 | 0.619 | 0.26 | 0.53 | 0.35 | 31.7 |
| Cohesión + marcadores (sin ajustar) | 0.454 | 0.574 | 0.35 | 0.78 | 0.48 | 33.0 |
| Párrafos + mín. 8 frases (MeDRA) | 0.379 | 0.400 | 0.61 | 0.45 | 0.51 | 13.3 |
| Cohesión + marcadores (ajustado) | 0.430 | 0.447 | 0.46 | 0.35 | 0.39 | 13.3 |

## Tipo de paso (en las fronteras de la referencia)

Clasificador: TF-IDF (palabras iniciales, palabras del tramo, marcador del léxico, primer tramo) y regresión logística; C = 1, pesos de clase balanced, elegidos por validación cruzada agrupada por traza en train. Datos: las 302 trazas anotadas (las 30 de evaluación y las de eval/train/), divididas en train (241 trazas, 4337 pasos) y test (61 trazas, 1104 pasos): 80/20, semilla 0, estratificado por modelo de origen. Regla de marcadores: el tipo del marcador que abre el tramo, «development» si no hay (la primera versión de MeDRA).

| Método | Test: exactitud | Test: F1 macro |
|---|---|---|
| Clasificador | 0.68 | 0.62 |
| Regla de marcadores | 0.32 | 0.29 |
| Siempre «development» | 0.19 | 0.05 |

Validación cruzada de 10 particiones sobre las 302 trazas, agrupada por traza (5441 pasos): clasificador 0.71 de exactitud y 0.66 de F1 macro; regla 0.35 y 0.31; siempre «development» 0.18 y 0.05.

Test por origen:

| Origen | Trazas | Pasos | Clasificador: exactitud | F1 macro | Regla: exactitud | F1 macro |
|---|---|---|---|---|---|---|
| DeepSeek | 29 | 605 | 0.62 | 0.58 | 0.23 | 0.16 |
| OpenThoughts (DeepSeek-R1) | 32 | 499 | 0.75 | 0.67 | 0.43 | 0.40 |

Curva de aprendizaje (test, entrenando con subconjuntos aleatorios de train):

| Trazas de entrenamiento | Pasos | Exactitud | F1 macro |
|---|---|---|---|
| 25 | 464 | 0.61 | 0.53 |
| 50 | 864 | 0.63 | 0.57 |
| 100 | 1779 | 0.65 | 0.58 |
| 150 | 2695 | 0.67 | 0.61 |
| 200 | 3601 | 0.67 | 0.61 |
| 241 | 4337 | 0.68 | 0.62 |

Por tipo, en test:

| Tipo | Clasificador P | R | F1 | Regla F1 | Casos |
|---|---|---|---|---|---|
| alternative | 0.46 | 0.56 | 0.51 | 0.16 | 146 |
| backtrack | 0.29 | 0.34 | 0.31 | 0.20 | 29 |
| conclusion | 0.83 | 0.72 | 0.78 | 0.54 | 258 |
| development | 0.57 | 0.73 | 0.64 | 0.32 | 207 |
| planning | 0.77 | 0.71 | 0.74 | 0.26 | 109 |
| verification | 0.82 | 0.69 | 0.75 | 0.23 | 355 |

Confusión del clasificador en test (referencia → predicción): alternative->alternative: 82, alternative->backtrack: 4, alternative->conclusion: 6, alternative->development: 28, alternative->planning: 7, alternative->verification: 19, backtrack->alternative: 6, backtrack->backtrack: 10, backtrack->conclusion: 1, backtrack->development: 7, backtrack->verification: 5, conclusion->alternative: 23, conclusion->backtrack: 3, conclusion->conclusion: 187, conclusion->development: 28, conclusion->planning: 8, conclusion->verification: 9, development->alternative: 18, development->backtrack: 4, development->conclusion: 15, development->development: 151, development->planning: 3, development->verification: 16, planning->alternative: 6, planning->conclusion: 11, planning->development: 9, planning->planning: 77, planning->verification: 6, verification->alternative: 43, verification->backtrack: 14, verification->conclusion: 4, verification->development: 44, verification->planning: 5, verification->verification: 245

## Conceptos clave (burbujas)

| Método | Precisión | Cobertura | F1 | F1 flexible |
|---|---|---|---|---|
| MeDRA (burbujas) | 0.29 | 0.60 | 0.39 | 0.54 |
| Frecuencia (top-16) | 0.29 | 0.60 | 0.39 | 0.58 |

Flexible: cuenta como acierto si las palabras de un término contienen las del otro («odd number» y «odd»).

## Temas

| Agrupación | Precisión B³ | Cobertura B³ | F1 B³ | Términos anotados encontrados |
|---|---|---|---|---|
| Louvain (MeDRA) | 0.58 | 0.66 | 0.61 | 85% |
| Aglomerativa (coseno, media) | 0.53 | 0.81 | 0.61 | 77% |

## Por traza (MeDRA: párrafos + mínimo)

| Traza | Fuente | Split | Frases | Tramos ref. | Tramos MeDRA | Pk | WindowDiff |
|---|---|---|---|---|---|---|---|
| en-cod-anagrams | deepseek | test | 204 | 16 | 18 | 0.278 | 0.303 |
| en-cod-brackets | deepseek | dev | 330 | 21 | 20 | 0.217 | 0.264 |
| en-cod-dedupe | deepseek | test | 158 | 24 | 11 | 0.323 | 0.335 |
| en-cod-intervals | deepseek | dev | 176 | 15 | 14 | 0.218 | 0.235 |
| en-cod-lru | deepseek | dev | 101 | 9 | 8 | 0.379 | 0.432 |
| en-cod-palindrome | deepseek | dev | 136 | 11 | 10 | 0.138 | 0.154 |
| en-cod-search | deepseek | test | 79 | 13 | 6 | 0.250 | 0.276 |
| en-log-hats | deepseek | dev | 149 | 16 | 12 | 0.368 | 0.382 |
| en-log-knights | deepseek | dev | 82 | 11 | 6 | 0.282 | 0.295 |
| en-log-league | deepseek | dev | 129 | 15 | 8 | 0.368 | 0.368 |
| en-log-liars | deepseek | test | 138 | 16 | 13 | 0.254 | 0.261 |
| en-log-pets | deepseek | test | 97 | 15 | 10 | 0.223 | 0.245 |
| en-log-schedule | deepseek | dev | 253 | 21 | 18 | 0.239 | 0.251 |
| en-mat-clock | deepseek | dev | 110 | 11 | 8 | 0.286 | 0.314 |
| en-mat-coins | deepseek | dev | 205 | 17 | 18 | 0.276 | 0.291 |
| en-mat-dice | deepseek | dev | 80 | 12 | 7 | 0.234 | 0.247 |
| en-mat-digits | deepseek | dev | 176 | 12 | 12 | 0.207 | 0.213 |
| en-mat-ladder | deepseek | dev | 121 | 18 | 11 | 0.237 | 0.246 |
| en-mat-powers | deepseek | test | 86 | 11 | 8 | 0.268 | 0.280 |
| en-mat-semicircle | deepseek | test | 76 | 10 | 6 | 0.194 | 0.222 |
| en-mat-square | deepseek | test | 79 | 9 | 6 | 0.147 | 0.147 |
| en-mat-trains | deepseek | dev | 120 | 13 | 9 | 0.139 | 0.174 |
| ot-cod-tasks | openthoughts | dev | 153 | 12 | 15 | 0.422 | 0.422 |
| ot-cod-yen | openthoughts | test | 146 | 15 | 17 | 0.482 | 0.525 |
| ot-log-board | openthoughts | dev | 62 | 10 | 7 | 0.322 | 0.322 |
| ot-log-calculator | openthoughts | test | 115 | 12 | 7 | 0.218 | 0.236 |
| ot-log-krakozyabrs | openthoughts | dev | 128 | 13 | 15 | 0.293 | 0.325 |
| ot-mat-plums | openthoughts | dev | 71 | 9 | 8 | 0.433 | 0.463 |
| ot-mat-trail | openthoughts | dev | 57 | 11 | 5 | 0.296 | 0.315 |
| ot-sci-enthalpy | openthoughts | test | 164 | 20 | 16 | 0.438 | 0.438 |
