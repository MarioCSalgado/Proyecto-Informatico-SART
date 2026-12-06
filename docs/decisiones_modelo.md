# Decisiones abiertas del modelo (04/12/2026)

Cuatro decisiones de la tabla «Qué falta» de `docs/avance.md` que tocan el pronóstico y la alerta. Para cada una:
qué se midió, las opciones y una recomendación. **El equipo elige**; después se pasa al informe y a
`docs/pendientes_informe.md`. Cifras de `docs/resultados/` y de la regresión del backtest (PR #38).

| # | Decisión | Recomendación | Pendientes |
|---|---|---|---|
| D1 | ¿El sistema pasa al ensamble GLM + gradient boosting? | **No en esta entrega.** Se documenta como alternativa evaluada y mejora futura | #64 |
| D2 | ¿Se reformula TC-03 («WAPE bajo la línea base»)? | **Sí**: el criterio pasa a ser la alerta, que es lo que el sistema comunica | #60 |
| D3 | ¿Se cambia k o los umbrales al inicio del invierno? | **No.** Se mantiene k = 0,4 y se declara el riesgo de un invierno suave | #62 |
| D4 | TC-12 y RF-4: ¿se habilita el pronóstico de MP2,5? ¿Qué exige TC-12? | **RF-4 sigue con SINCA.** TC-12 exige ≥ 10 días sobre 50 y una precisión mínima | #61, #65 |

## D1 · ¿Ensamble o GLM? (#64)

Mismas 5.004 semanas-centro de prueba (33 centros, 2024 al 22/11/2026), todo calibrado con años anteriores a 2024
(`docs/resultados/exploracion_modelos.md`):

| Modelo | k | WAPE | Precisión | Sensibilidad | F1 | Cobertura 90 % |
|---|---|---|---|---|---|---|
| Ensamble 0,6 × GLM + 0,4 × gradient boosting | 0,2 | **13,88 %** | 0,708 | 0,650 | 0,678 | 93,4 % |
| GLM quasi-Poisson (actual) | 0,4 | 14,89 % | 0,709 | 0,652 | 0,680 | 91,4 % |
| Línea base: semana anterior | 0 | 14,86 % | 0,681 | 0,681 | 0,681 | 96,6 % |

- El ensamble pronostica mejor el número de consultas (−1,0 punto de WAPE), pero **la alerta queda igual**:
  F1 0,678 frente a 0,680, con precisión y sensibilidad casi idénticas. Lo que el sistema comunica cada lunes es la alerta.
- Pasarlo al sistema no es menor: scikit-learn en la imagen de Docker (hoy solo en el extra `analisis`), un
  `pronosticar_semana` nuevo, un intervalo propio (el del GLM sale de su varianza; el del ensamble habría que
  construirlo y validarlo), k = 0,2 en el YAML, rehacer la regresión del backtest y las cifras de RNF-Q y TC-03/04/11.
- El GLM es la ciencia aplicada declarada en CI-1 (cap. 4): coeficientes interpretables y supuestos explícitos. Con
  el ensamble, esa sección tendría que explicar también el gradient boosting.

**Recomendación: mantener el GLM.** En el informe (§2.7 y cap. 4) se presenta la búsqueda de 8 modelos y el
ensamble como mejora futura, con la razón: mejora el conteo, no la alerta.

## D2 · ¿Se reformula TC-03? (#60)

TC-03 pide «WAPE bajo la línea base». En WAPE el GLM empata con la semana anterior y el resultado depende del
período: 14,89 % frente a 14,86 % con los datos al 22/11 (pierde por 0,03), y 14,91 % frente a 14,93 % en la
regresión del backtest (gana por 0,02). Donde sí se separa es en la alerta: el GLM cumple RNF-Q-2
(precisión 0,709 ≥ 0,70) y la semana anterior no (0,681).

| Opción | Qué implica |
|---|---|
| A. Reformular (recomendada) | TC-03: «WAPE ≤ 15 % (RNF-Q-1) y la alerta cumple RNF-Q-2 (precisión ≥ 0,70 y sensibilidad ≥ 0,60), que la línea base “semana anterior” no cumple». Se declara el empate en WAPE con sus cifras |
| B. Mantener TC-03 tal cual | Queda como «no cumplido por 0,03 puntos» con el panel al 15/11 y «cumplido» en la regresión: una prueba que cambia de resultado según el corte no sirve |
| C. Adoptar el ensamble (D1) | TC-03 se cumpliría por 1,0 punto, con todo el costo de D1 |

**Recomendación: A.** Es honesto con el empate y mide lo que el sistema hace.

## D3 · ¿Cambiar k o los umbrales al inicio del invierno? (#62)

El invierno 2025 reproducido sin información futura (TC-19, `docs/resultados/tc19_invierno_2025.md`) dio
precisión 0,31 y sensibilidad 0,50, lejos del backtest (0,71 y 0,66). Con el mismo archivo se puede ver qué habría
pasado con otro k (la alerta es pronóstico + k · desviación > umbral; **más k = más alertas**):

| k | Alertas | Aciertos | Precisión | Sensibilidad |
|---|---|---|---|---|
| 0 | 16 | 7 | 0,44 | 0,25 |
| 0,2 | 32 | 11 | 0,34 | 0,39 |
| **0,4 (actual)** | **45** | **14** | **0,31** | **0,50** |
| 0,6 | 71 | 18 | 0,25 | 0,64 |
| 0,8 | 94 | 23 | 0,24 | 0,82 |
| 1,0 | 139 | 25 | 0,18 | 0,89 |

- **Ningún k cumple las dos metas en 2025.** Bajar k sube la precisión, pero a 0,44 como máximo y dejando pasar
  3 de cada 4 semanas altas. Subirlo empeora la precisión.
- La causa es el invierno, no el k: hubo 28 semanas altas en 726 semanas-centro (3,9 %). Con tan pocos casos,
  cualquier regla tiene precisión baja. Las alertas falsas se concentran en la SE 19 a 25 (29 alertas, 10 aciertos).
- k = 0,4 se eligió con 2023 (validación) y la calibración de #60 llegó al mismo valor por su cuenta. Cambiarlo
  mirando 2025 sería ajustar con los datos de prueba.
- Umbrales distintos al inicio de la temporada serían una regla nueva sin validar, y RB-3 ya los recalcula cada año.

**Recomendación: mantener k = 0,4 y los umbrales.** En el informe: el riesgo R-8 («en un invierno suave la
precisión cae») con estas cifras, y recordar que el sistema informa, no decide: una alerta es «posible alza», y el
historial (RF-10) deja ver cuántas se cumplieron.

## D4 · TC-12 y el pronóstico de MP2,5 (#61, #65)

- El pronóstico de Open-Meteo no ve los episodios de Concepción: en los 7 días sobre 50 µg/m³ desde 2024, su
  análisis histórico marcó 7–15 µg/m³ (Kingston: 51–63). 0 aciertos con cualquier umbral.
- El mejor modelo propio (B5, regresión logística) acierta 4 de 7, pero con precisión 0,05: 1 de cada 20 avisos
  sería correcto.
- Hoy TC-12 no es evaluable (una emisión guardada, 0 días comparables). Sin un mínimo, 1 día acertado bastaría
  para habilitar el pronóstico.

| Pregunta | Recomendación |
|---|---|
| ¿RF-4 usa el pronóstico de Open-Meteo? | **No.** Sigue con las observaciones de SINCA (Kingston de respaldo), aunque TC-12 llegara a cumplirse |
| ¿Mínimo de días sobre 50 para evaluar TC-12? | **10 días**. En Kingston hubo 51 de 2015 a 2025 (unos 4,6 al año, pero solo 3 en 2025), así que se juntan en 2 a 4 inviernos. Va al YAML |
| ¿TC-12 exige también precisión? | **Sí.** Proponer ≥ 0,30 (1 de cada 3 avisos correcto) como punto de partida; sin esto B5 «cumpliría» con 0,05 |
| ¿Cuándo se mide de verdad? | Invierno 2027, con las emisiones que guarda el planificador |

**Atraso de SINCA (medido hoy):** el 04/12/2026 a las 15:00, Kingston College ya tenía el promedio del 03/12
(«no validado») y el del 04/12 vacío, o sea **1 día de atraso**. `retraso_dias: 2` en el YAML queda como margen
conservador. Falta repetir la medición a las 07:00, que es cuando corre la alerta ambiental, antes de bajarlo.

## Si el equipo acepta las recomendaciones

| Decisión | Código | Informe |
|---|---|---|
| D1 | Nada | §2.7 y cap. 4: búsqueda de modelos, tabla y ensamble como mejora futura |
| D2 | Nada (la regresión ya prueba WAPE ≤ 15 % y la alerta) | §11 TC-03 con el criterio nuevo y el empate |
| D3 | Nada | Riesgo R-8 con la tabla de k; TC-19 con el resultado del invierno 2025 |
| D4 | YAML: mínimo de 10 días y precisión mínima para TC-12; la evaluación los lee | RF-4, RNF-Q-4 y TC-12: SINCA, la evidencia de Open-Meteo y el criterio nuevo |
