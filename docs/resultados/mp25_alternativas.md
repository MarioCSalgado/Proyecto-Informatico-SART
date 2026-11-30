# MP2,5 alto en Concepción: alternativas al pronóstico de Open-Meteo (RF-4, TC-12)

Generado con `herramientas/evaluar_mp25.py` (no editar a mano; la conclusión está en `docs/pendientes_informe.md`).
Kingston College, días con promedio sobre 50 µg/m³; prueba desde el 2024-01-01 hasta el
2026-11-24. Los métodos B eligen su corte con validación cruzada por año en 2009–2023 (sin 2020 ni
2021), entrenan con esos años y se miden una vez en la prueba. La meteorología del día (temperatura, humedad,
viento y capa de mezcla) es la observada: equivale a un pronóstico del tiempo perfecto, así que B2 a B4 son
algo optimistas. SINCA
se publica con 2 días de atraso: la mañana anterior a cada día solo se
conoce hasta 3 días antes.

Días sobre 50 por año: 2009: 44, 2010: 47, 2011: 35, 2012: 83, 2013: 17, 2014: 2, 2015: 7, 2016: 14, 2017: 4, 2018: 9, 2019: 5, 2020: 1, 2021: 1, 2022: 2, 2023: 1, 2024: 4, 2025: 3.

Valor de Open-Meteo (análisis) en los días altos de la prueba (Kingston → Open-Meteo, µg/m³):
2024-05-17: 55 → 7.6; 2024-05-24: 63 → 7; 2024-05-27: 62 → 10.4; 2024-07-22: 54 → 7.3; 2025-06-03: 53 → 12.5; 2025-07-02: 51 → 14.9; 2025-07-03: 53 → 8.5.

| Método | Días | Días altos | Avisos | Aciertos | Sensibilidad | Precisión | ¿Cumple TC-12? |
|---|---|---|---|---|---|---|---|
| A. Open-Meteo histórico, umbral 50 | 1023 | 7 | 2 | 0 | 0,00 | 0,00 | no |
| A. Open-Meteo histórico, umbral 35 | 1023 | 7 | 2 | 0 | 0,00 | 0,00 | no |
| A. Open-Meteo histórico, umbral 25 | 1023 | 7 | 6 | 0 | 0,00 | 0,00 | no |
| B1. Logística: SINCA + estación del año · validación cruzada 2009–2023 (corte 0,100) | 3714 | 252 | 553 | 152 | 0,60 | 0,27 | sí |
| B1. Logística: SINCA + estación del año · prueba 2024 → | 1023 | 7 | 30 | 2 | 0,29 | 0,07 | no |
| B2. Logística: + temperatura y humedad · validación cruzada 2009–2023 (corte 0,050) | 2524 | 41 | 175 | 21 | 0,51 | 0,12 | sí |
| B2. Logística: + temperatura y humedad · prueba 2024 → | 1023 | 7 | 88 | 4 | 0,57 | 0,05 | sí |
| B3. Logística: + viento y capa de mezcla · validación cruzada 2009–2023 (corte 0,050) | 2524 | 41 | 201 | 25 | 0,61 | 0,12 | sí |
| B3. Logística: + viento y capa de mezcla · prueba 2024 → | 1023 | 7 | 86 | 2 | 0,29 | 0,02 | no |
| B4. Logística: solo meteorología y estación · validación cruzada 2009–2023 (corte 0,500) | 2605 | 44 | 0 | 0 | 0,00 | — | no |
| B4. Logística: solo meteorología y estación · prueba 2024 → | 1023 | 7 | 0 | 0 | 0,00 | — | no |
| B5. Logística: cada día publicado + temperatura y humedad · validación cruzada 2009–2023 (corte 0,050) | 2434 | 41 | 178 | 22 | 0,54 | 0,12 | sí |
| B5. Logística: cada día publicado + temperatura y humedad · prueba 2024 → | 1023 | 7 | 78 | 4 | 0,57 | 0,05 | sí |
| C. Persistencia del último día publicado | 1023 | 7 | 7 | 1 | 0,14 | 0,14 | no |

El método A usa el análisis de Open-Meteo, no pronósticos emitidos antes de cada día: sirve como cota superior
de lo que daría su pronóstico. Con tan pocos días altos en la prueba, cada acierto mueve mucho la sensibilidad.
