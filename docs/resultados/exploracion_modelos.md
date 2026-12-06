# Exploración de modelos de demanda (CI-1, RF-2, RNF-Q-1, Q-2)

Generado con `herramientas/explorar_modelos.py` (no editar a mano; la conclusión está en
`docs/pendientes_informe.md`). Mismas 5004 semanas-centro de prueba para todos (33
centros, del 2023-12-31 al 2026-11-22). Hiperparámetros, pesos
y k se eligen entrenando hasta 2022 y validando en 2023; la prueba se mide una vez. k: el de mayor sensibilidad
con precisión ≥ 0,70 en la validación.

| Modelo | k | WAPE | Precisión | Sensibilidad | F1 | Alertas | Cobertura 90 % |
|---|---|---|---|---|---|---|---|
| Ensamble GLM + gradient boosting (peso 0,6) | 0,2 | 13,88 % | 0,708 | 0,650 | 0,678 | 322 | 0,934 |
| Ensamble GLM + semana anterior (peso 0,6) | 0,3 | 14,26 % | 0,680 | 0,695 | 0,687 | 359 | 0,921 |
| Gradient boosting Poisson (más regularizado) | 0,0 | 14,43 % | 0,673 | 0,692 | 0,683 | 361 | 0,810 |
| Línea base: semana anterior | 0,0 | 14,86 % | 0,681 | 0,681 | 0,681 | 351 | 0,966 |
| GLM quasi-Poisson (actual) | 0,4 | 14,89 % | 0,709 | 0,652 | 0,680 | 323 | 0,914 |
| Gradient boosting Poisson | 0,0 | 15,03 % | 0,660 | 0,698 | 0,679 | 371 | 0,692 |
| Binomial Negativa + extras (α = 0,03) | 0,0 | 15,08 % | 0,756 | 0,661 | 0,705 | 307 | 0,894 |
| GLM + año anterior y tendencia corta | 0,0 | 15,11 % | 0,770 | 0,621 | 0,688 | 283 | 0,914 |
