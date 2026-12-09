# Hallazgos de la validación de operación

Registro del **07/12/2026**, rama `docs/manuales-sart`, código validado `d55ecb1` (base `7ba2602`).
Complementa la [validación de respaldos y restauración](validacion_operacion.md#validación-de-respaldos-y-restauración-43).
**No se corrigió código de producción.** La propuesta siguiente requiere implementación y pruebas en otra tarea.

## Archivo local parcial tras timeout de pg_dump

**Defecto reproducido con fallo controlado.** `crear_respaldo` abre directamente el nombre final `.dump`.
Si `subprocess.run` lanza `TimeoutExpired`, se cierra el archivo, pero no se alcanza la eliminación que se
ejecuta después para un código de salida distinto de cero o un archivo vacío. El tiempo límite actual es
1.800 segundos; en el ensayo se simuló la excepción, sin esperar ese plazo.

Referencias: [creación y listado local](../backend/sart/tareas/respaldo.py) y
[comando de respaldo y registro de fallos](../backend/sart/respaldo.py).

### Evidencia obtenida

- Ensayo en un directorio exclusivo, con salida de `pg_dump` y timeout simulados; no hubo conexiones externas.
- Quedó un archivo final con nombre reconocido y **17 bytes**, correspondientes a `parcial de prueba`.
- `respaldos()` lo devolvió y `sart.respaldo listar` lo incluyó con salida exitosa. Se conservaron
  `practical.json`, `timeout_listing.log` y el archivo de prueba fuera del repositorio, en `sart_ops43_8d0b6c71/`.
- No se probó ni observó pérdida de respaldos habituales. El riesgo de retención se deduce de que
  `podar_respaldos()` utiliza el mismo listado sin comprobar la integridad de sus archivos.

### Reproducción segura

1. Utilice una copia de pruebas con las dependencias del backend instaladas y su entorno Python activado.
2. Guarde el siguiente bloque como script temporal **fuera del repositorio** y ejecútelo con ese intérprete.
   No necesita PostgreSQL, Docker ni R2: tanto la construcción del comando como su ejecución se simulan.
3. Compruebe que aparece un archivo de 17 bytes y que el listado de producción lo reconoce. El directorio
   temporal se elimina al terminar; no utilice una carpeta de respaldos existente.

```python
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import subprocess

from sart.tareas import respaldo


def agotar_tiempo(argv, **opciones):
    opciones["stdout"].write(b"parcial de prueba")
    raise subprocess.TimeoutExpired(argv, opciones["timeout"])


with TemporaryDirectory(prefix="sart_timeout_reproduccion_") as temporal:
    carpeta = Path(temporal)
    with (
        patch.object(respaldo, "comando", return_value=(["pg_dump_simulado"], {})),
        patch.object(respaldo.subprocess, "run", side_effect=agotar_tiempo),
    ):
        try:
            respaldo.crear_respaldo(
                "postgresql+psycopg://prueba@127.0.0.1:1/base_prueba",
                carpeta,
                [],
                ahora=datetime(2026, 12, 7, 4, 30),
            )
        except subprocess.TimeoutExpired:
            pass
        else:
            raise AssertionError("Se esperaba TimeoutExpired")

    archivos = respaldo.respaldos(carpeta)
    assert len(archivos) == 1
    assert archivos[0].stat().st_size == 17
    print(archivos[0].name, archivos[0].stat().st_size)
```

Salida esperada con el defecto presente: `base_prueba_20261207_043000.dump 17`. Este bloque describe la
reproducción; no es una prueba de regresión que deba conservar ese comportamiento una vez corregido.
En el cierre documental 4.4 no se volvió a ejecutar.

### Consecuencias y actuación provisional

El archivo puede confundirse con una copia utilizable por su nombre y tamaño. En una creación posterior,
la retención podría contarlo entre las copias conservadas y reducir el número de copias realmente
recuperables. Esta consecuencia se identificó por lectura del código; no se ensayó eliminando copias válidas.
La existencia del archivo no transforma una corrida fallida en exitosa.

Hasta corregirlo, revise logs, corrida e índice después de un timeout. Antes de repetir una creación que
aplique retención, coordine la identificación y separación del parcial sin eliminar copias verificadas.
No lo considere respaldo válido ni elimine archivos basándose únicamente en su tamaño o antigüedad.
Consulte la [verificación del manual](manual_operacion.md#22-verificar-respaldos-y-atender-fallos).

### Propuesta de solución, sin implementar

1. Escribir en un temporal exclusivo de la misma carpeta, con una extensión que no reconozcan listado y poda.
2. Publicar el nombre final mediante renombrado atómico, sin reemplazar una copia anterior, solo tras
   finalizar `pg_dump` correctamente y comprobar un archivo no vacío. Una inspección de índice puede
   añadir control, pero no sustituye restaurar.
3. Limpiar el temporal ante timeout, error de E/S o fallo del proceso; preservar el diagnóstico y la ruta
   de registro y aviso de la corrida fallida. No borrar ni sobrescribir una copia válida anterior.
4. Evitar colisiones de nombres entre ejecuciones; definir también el tratamiento de temporales de procesos
   interrumpidos, sin borrar automáticamente los que todavía estén en uso.

Pruebas necesarias al implementar: timeout tras escribir, retorno fallido, archivo vacío, error de E/S,
publicación exitosa, preservación de copias anteriores y exclusión de temporales del listado y la retención.
**Estado: pendiente de corrección y regresión.** El cierre documental no resuelve el defecto ni certifica
RPO/RTO de producción.
