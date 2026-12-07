# Eficiencia de MeDRA

`python -m eval.bench`, 2026-12-04, commit 051679c (+ cambios sin commit). Máquina: Windows-11-10.0.26300-SP0, AMD64 Family 25 Model 116 Stepping 1, AuthenticAMD, Python 3.13.7.

31077 palabras en 31077 trozos de una palabra, 4372 actualizaciones (una por trozo que cierra al menos una frase). Minero + presentador en cada actualización (sin el límite de 5 vistas/s del servidor): 1213.02 s en total, **25.6 palabras/s** sostenidas de media.

| Palabras ya recibidas | Actualizaciones | Minero p50 (ms) | Minero p95 (ms) | Total p50 (ms) | Total p95 (ms) | Vista p50 (KB) | Memoria máx. (MB) |
|---|---|---|---|---|---|---|---|
| 1-5000 | 686 | 29.8 | 58.7 | 46.2 | 89.7 | 14.2 | 640 |
| 5001-10000 | 806 | 77.3 | 182.1 | 126.3 | 233.6 | 14.8 | 654 |
| 10001-15000 | 748 | 123.6 | 256.3 | 213.3 | 351.2 | 15.2 | 669 |
| 15001-20000 | 774 | 169.5 | 325.7 | 304.1 | 472.0 | 15.5 | 682 |
| 20001-25000 | 626 | 203.6 | 372.8 | 380.7 | 556.9 | 15.7 | 684 |
| 25001-30000 | 556 | 235.7 | 416.9 | 461.1 | 649.1 | 16.2 | 680 |
| 30001-35000 | 176 | 267.1 | 451.6 | 520.9 | 713.1 | 16.0 | 683 |

Memoria del proceso al empezar (modelos de spaCy cargados): 622 MB.

Perfil (cProfile) de 40 actualizaciones tras 5000 palabras: 191.0 ms por actualización con el perfilador.

| Etapa | Parte del tiempo |
|---|---|
| spaCy y extracción de términos (oraciones nuevas) | 2% |
| Segmentación (huecos y tramos) | 8% |
| TF-IDF por tramo | 2% |
| Temas (Louvain) | 35% |
| Modelos Pydantic (en todas las etapas) | 4% |
| Presentador (total) | 44% |

Perfil (cProfile) de 40 actualizaciones tras 25000 palabras: 954.8 ms por actualización con el perfilador.

| Etapa | Parte del tiempo |
|---|---|
| spaCy y extracción de términos (oraciones nuevas) | 0% |
| Segmentación (huecos y tramos) | 8% |
| TF-IDF por tramo | 2% |
| Temas (Louvain) | 26% |
| Modelos Pydantic (en todas las etapas) | 4% |
| Presentador (total) | 55% |
