"""Planificador de las corridas programadas (RNF-P-1, RNF-P-2, TC-13, T11).

Uso, desde ``backend/`` (en Docker Compose es el servicio ``planificador``)::

    .venv/Scripts/python -m sart.planificador              # queda corriendo
    .venv/Scripts/python -m sart.planificador --mostrar    # muestra lo que correría en las próximas 24 h

Cada minuto revisa qué tareas tocan según ``horarios`` (``sart.dominio.planificador``) y las corre una por
una, cada una en su propio proceso (``python -m …``): si una falla o se cae, el planificador sigue y la
siguiente corre igual. Cada tarea registra su corrida en la base (RNF-M-3); aquí solo queda el log. Lee los
parámetros en cada vuelta, así que un cambio de horario en el YAML rige sin reiniciar. Al arrancar no pone al
día las corridas perdidas, salvo el ciclo anual ya activado por una ingesta válida del DEIS.

Si ``HC_PING_URL`` está definida (``https://hc-ping.com/<ping key>``), avisa a Healthchecks.io el inicio y el
código de salida de cada tarea, en la revisión ``sart-<tarea>``. Healthchecks manda el correo al administrador
si una tarea falla o no llega a su hora; como el seguimiento corre cada hora, también avisa si se cae el
servidor (RF-1 E1, RNF-M-3). Solo viajan el nombre de la tarea y el código (RNF-S-5).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time as reloj
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sart.configuracion import obtener_configuracion
from sart.dominio.planificador import ErrorHorarios, Tarea, tareas_debidas
from sart.parametros import ErrorParametros, cargar_parametros

Ejecutor = Callable[[Tarea], int]
Aviso = Callable[[str, str], None]


def _log(mensaje: str) -> None:
    print(f"{datetime.now(UTC):%Y-%m-%d %H:%M:%S} UTC · {mensaje}", flush=True)


def avisar_healthchecks(nombre: str, estado: str) -> None:
    """Avisa ``start`` o el código de salida a Healthchecks.io; sin ``HC_PING_URL`` no hace nada.

    ``?create=1`` crea la revisión la primera vez. Si Healthchecks no responde, solo queda en el log: un aviso
    perdido no puede detener las corridas.
    """
    base = obtener_configuracion().hc_ping_url
    if not base:
        return
    try:
        urllib.request.urlopen(f"{base.rstrip('/')}/sart-{nombre}/{estado}?create=1", timeout=10)
    except OSError as error:  # URLError y los tiempos de espera son OSError
        _log(f"{nombre}: no se pudo avisar a Healthchecks ({error})")


def ejecutar_en_proceso(tarea: Tarea) -> int:
    """Corre la tarea como ``python -m …`` y devuelve su código de salida."""
    try:
        return subprocess.run([sys.executable, "-m", *tarea.comando], check=False).returncode
    except OSError as error:
        _log(f"{tarea.nombre}: no se pudo iniciar ({error})")
        return 1


def una_vuelta(
    desde: datetime,
    hasta: datetime,
    ejecutar: Ejecutor = ejecutar_en_proceso,
    avisar: Aviso = avisar_healthchecks,
) -> list[tuple[str, int]]:
    """Corre lo que toca en ``(desde, hasta]``; devuelve (tarea, código) de cada una."""
    parametros = cargar_parametros()
    resultados = []
    for momento, tarea in tareas_debidas(desde, hasta, parametros["horarios"], parametros["zona_horaria"]):
        _log(f"{tarea.nombre} ({momento:%H:%M} hora local): python -m {' '.join(tarea.comando)}")
        avisar(tarea.nombre, "start")
        codigo = ejecutar(tarea)
        # Healthchecks acepta códigos 0–255; uno negativo (proceso matado por una señal) va como «fail»
        avisar(tarea.nombre, str(codigo) if 0 <= codigo <= 255 else "fail")
        _log(f"{tarea.nombre}: {'terminó bien' if codigo == 0 else f'falló con código {codigo}'}")
        resultados.append((tarea.nombre, codigo))
    return resultados


def correr(ejecutar: Ejecutor = ejecutar_en_proceso) -> None:  # pragma: no cover (ciclo infinito)
    desde = datetime.now(UTC)
    _log("planificador iniciado")
    codigo = ejecutar(Tarea("recuperar_umbrales", ("sart.tareas.umbrales_tras_ingesta",), None))
    _log(f"recuperación anual: código {codigo}; continúa la programación habitual")
    while True:
        reloj.sleep(max(1.0, 60 - datetime.now(UTC).second))
        hasta = datetime.now(UTC)
        try:
            una_vuelta(desde, hasta, ejecutar)
        except (ErrorParametros, ErrorHorarios, KeyError) as error:
            _log(f"no se pudieron leer los horarios: {error}")
        desde = hasta


def mostrar(ahora: datetime | None = None) -> str:
    parametros = cargar_parametros()
    ahora = ahora or datetime.now(UTC)
    filas = tareas_debidas(
        ahora, ahora + timedelta(hours=24), parametros["horarios"], parametros["zona_horaria"]
    )
    return "\n".join(f"{m:%a %d/%m %H:%M} · {t.nombre}: python -m {' '.join(t.comando)}" for m, t in filas)


def main(argv: list[str] | None = None) -> int:
    analizador = argparse.ArgumentParser(
        prog="python -m sart.planificador", description=__doc__.splitlines()[0]
    )
    analizador.add_argument("--mostrar", action="store_true", help="lo que correría en las próximas 24 h")
    args = analizador.parse_args(argv)
    try:
        if args.mostrar:
            print(mostrar())
            return 0
        correr()  # pragma: no cover
    except (ErrorParametros, ErrorHorarios, KeyError) as error:
        print(f"No se pudo iniciar el planificador: {error}", file=sys.stderr)
        return 1
    return 0  # pragma: no cover


if __name__ == "__main__":
    sys.exit(main())
