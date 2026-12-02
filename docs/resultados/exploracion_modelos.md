# Exploración de modelos de demanda (CI-1, RF-2, RNF-Q-1, Q-2)

Generado con `herramientas/explorar_modelos.py` (no editar a mano; la conclusión está en
`docs/pendientes_informe.md`). Mismas 4972 semanas-centro de prueba para todos (33
centros, del 2023-12-31 al 2026-11-15). Hiperparámetros, pesos
y k se eligen entrenando hasta 2022 y validando en 2023; la prueba se mide una vez. k: el de mayor sensibilidad
con precisión ≥ 0,70 en la validación.

| Modelo | k | WAPE | Precisión | Sensibilidad | F1 | Alertas | Cobertura 90 % |
|---|---|---|---|---|---|---|---|
| Ensamble GLM + gradient boosting (peso 0,6) | 0,1 | 13,77 % | 0,733 | 0,632 | 0,679 | 303 | 0,935 |
| Ensamble GLM + semana anterior (peso 0,6) | 0,3 | 14,27 % | 0,680 | 0,695 | 0,687 | 359 | 0,921 |
| Gradient boosting Poisson (más regularizado) | 0,0 | 14,64 % | 0,666 | 0,704 | 0,684 | 371 | 0,798 |
| Línea base: semana anterior | 0,0 | 14,87 % | 0,683 | 0,681 | 0,682 | 350 | 0,967 |
| GLM quasi-Poisson (actual) | 0,4 | 14,90 % | 0,709 | 0,652 | 0,680 | 323 | 0,914 |
| Binomial Negativa + extras (α = 0,03) | 0,0 | 15,11 % | 0,756 | 0,661 | 0,705 | 307 | 0,894 |
| GLM + año anterior y tendencia corta | 0,0 | 15,14 % | 0,770 | 0,621 | 0,688 | 283 | 0,914 |
| Gradient boosting Poisson | 0,0 | 15,25 % | 0,649 | 0,712 | 0,679 | 385 | 0,681 |
