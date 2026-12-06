# TC-13 · Rollback de Docker cronometrado (RNF-P-1)

Medición del 02/12/2026 en este equipo (Windows 10, Docker Desktop, Compose v5.1.4). Criterio de TC-13:
rollback en **10 minutos o menos**. El rollback se cronometra desde que se decide volver atrás hasta que la
versión anterior responde.

## Resultado: cumple

| Rollback de `e3193f6` (con la migración 0009) a `bca21de` (hasta la 0008) | Tiempo |
|---|---|
| Con la caché de Docker (lo normal: el equipo ya construyó la versión anterior) | **59 s** |
| Sin caché (`docker compose build --no-cache --pull`, peor caso) | **243 s** (4 min 3 s) |

Desglose del rollback con caché: respaldo 6 s, bajar la migración 4 s, construir y levantar 44 s, verificar 5 s.

Despliegues medidos en la misma prueba: versión anterior desde cero en 179 s y subida a `main` en 166 s
(los dos ≤ 15 min, RNF-P-1).

Después del rollback:
- `/api/salud` respondió `ok` (parámetros, base de datos y MFA) y la web respondió 200.
- `alembic current` quedó en `0008`.
- Ninguna tabla perdió filas: centros, consultas, mediciones, umbrales, pronósticos, dotación y auditoría
  tienen los mismos conteos que antes del rollback. Solo hay más registros en `corrida`, porque los
  respaldos también se registran como corridas.
- La corrida semanal (`sart.tareas semanal`) volvió a correr bien sobre la versión anterior.

## Cómo se midió (sin tocar `sart_real`)

- Entorno aparte: proyecto de Compose `sart-rollback`, con su propia base `sart_rollback` en el puerto 5434,
  la web en el 8081, Mailpit en 1026/8026 e imágenes `sart-*-rollback`. El código salió de un `git worktree`.
- La base se llenó con los datos sintéticos de `datos/prueba`: 14 centros, 329.140 consultas y 41.326
  mediciones. Antes del rollback se recalcularon los umbrales y se corrió la semana con las dos versiones.
- Al terminar se borraron el entorno, su volumen, sus imágenes y el worktree.

## Procedimiento de rollback (para el manual de operación)

```bash
docker compose exec api python -m sart.respaldo crear        # 1. respaldo antes de tocar nada (RNF-D-2)
docker compose exec api alembic downgrade <revisión anterior> # 2. solo si la versión nueva trae migraciones,
                                                              #    y con la imagen NUEVA (la vieja no las conoce)
git checkout <versión anterior>                               # 3. volver al código anterior
docker compose up -d --build --wait                           # 4. reconstruir y levantar
curl http://localhost:8080/api/salud                          # 5. verificar: «ok» y alembic current
docker compose exec api alembic current
```

El orden de los pasos 2 y 3 importa. Al arrancar, la API corre `alembic upgrade head`. Si la base está en
una revisión que el código anterior no conoce, falla con «Can't locate revision». Por eso la migración se
baja antes de cambiar el código.

## Advertencias

- **Bajar la 0009 borra `ciclo_anual_umbrales`**, el control del recálculo anual (RF-3, RB-3). Antes de
  reactivar el sistema hay que revisar si se pierde evidencia de ese ciclo, como advierte
  `docs/validacion_umbrales_anuales.md`. En esta prueba la tabla estaba vacía, porque el recálculo se hizo
  a mano y no desde el planificador.
- El respaldo no guarda los datos de `consulta_semanal` ni de `medicion`, solo su estructura
  (`respaldo.tablas_sin_datos`), porque son fuentes públicas que se vuelven a descargar. Si un rollback
  necesitara restaurar el respaldo, hay que volver a descargar esas fuentes (TC-14).
- Para volver atrás sin construir hay que etiquetar las imágenes por versión (por ejemplo
  `sart-backend:e3193f6`). Hoy no hace falta, porque con caché el rollback toma menos de un minuto.
