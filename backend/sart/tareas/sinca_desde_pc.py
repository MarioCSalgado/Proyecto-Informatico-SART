"""Carga el MP2,5 de SINCA que bajó un PC con conexión de hogar (RF-1, RF-4, pendientes #74).

SINCA bloquea las IP de servidor; ``herramientas/sinca_desde_pc.py`` lo baja en un PC y deja un CSV por
estación en ``datos/sinca_pc``. Uso (en el servidor): ``python -m sart.tareas.sinca_desde_pc CARPETA``.
La carga de SINCA reemplaza lo que haya puesto WAQI esos días: el dato oficial manda.
"""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy.orm import Session

from sart.db.sesion import crear_motor
from sart.db.supuestos import parametros_vigentes
from sart.tareas.carga import cargar_sinca


def main(argv: list[str] | None = None) -> int:
    argumentos = sys.argv[1:] if argv is None else argv
    if len(argumentos) != 1 or not Path(argumentos[0]).is_dir():
        print("Uso: python -m sart.tareas.sinca_desde_pc CARPETA", file=sys.stderr)
        return 2
    motor = crear_motor()
    try:
        with Session(motor) as sesion:
            r = cargar_sinca(sesion, Path(argumentos[0]), parametros_vigentes(sesion))
    finally:
        motor.dispose()
    print(f"SINCA desde el PC: {r.filas} mediciones de {r.estaciones} estaciones ({r.sin_dato} sin dato).")
    if r.archivos_sin_estacion:
        print(f"Sin estación en el catálogo: {', '.join(r.archivos_sin_estacion)}", file=sys.stderr)
    return 0 if r.estaciones else 1


if __name__ == "__main__":
    sys.exit(main())
