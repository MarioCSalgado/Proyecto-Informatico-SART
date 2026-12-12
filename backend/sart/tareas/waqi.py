"""MP2,5 de SINCA vía WAQI cuando SINCA bloquea la descarga (RF-1, RF-4, pendientes #74).

SINCA responde 403 a toda IP de nube, así que la ingesta diaria no puede traer el MP2,5 desde Azure. El World
Air Quality Index Project (WAQI) republica las mismas mediciones de SINCA: cada hora, el AQI del promedio
móvil de 24 h. La lectura que cierra cerca de medianoche es el promedio del día; se devuelve a µg/m³ y se
guarda como dato no validado, solo si SINCA no trajo ese día (nunca lo pisa). Corre cada
``horarios.mp25_waqi_cada_minutos``; sin ``WAQI_TOKEN`` no hace nada.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, time
from typing import Any
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from sart.configuracion import obtener_configuracion
from sart.db.modelos import Estacion, Medicion
from sart.db.sesion import crear_motor
from sart.db.supuestos import parametros_vigentes
from sart.dominio.mp25 import dia_de_lectura_24h, mp25_desde_aqi
from sart.dominio.valores import (
    UNIDAD_POR_TIPO,
    CalidadDato,
    FuenteEstacion,
    OrigenMedicion,
    TipoMedicion,
)
from sart.tareas.carga import _insertar_o_actualizar

TIEMPO_ESPERA = 30
Lector = Callable[[str, float], dict[str, Any]]


def leer_feed(url: str, timeout: float) -> dict[str, Any]:
    with urlopen(Request(url, headers={"User-Agent": "SART (proyecto academico)"}), timeout=timeout) as r:
        return json.load(r)


@dataclass
class ResumenWaqi:
    guardadas: int = 0
    fuera_de_hora: int = 0
    fallidas: dict[str, str] = field(default_factory=dict)

    def texto(self) -> str:
        lineas = [
            f"MP2,5 vía WAQI: {self.guardadas} promedios diarios, {self.fuera_de_hora} lecturas fuera de hora"
        ]
        lineas += [f"  {nombre}: {motivo}" for nombre, motivo in self.fallidas.items()]
        return "\n".join(lineas)


def correr_waqi(
    sesion: Session, parametros: dict[str, Any], token: str, leer: Lector = leer_feed
) -> ResumenWaqi:
    cfg = parametros["descarga"]["waqi"]
    zona = ZoneInfo(parametros["zona_horaria"])
    estaciones = {
        e.nombre: e for e in sesion.scalars(select(Estacion).where(Estacion.fuente == FuenteEstacion.SINCA))
    }
    resumen, filas = ResumenWaqi(), []
    for nombre, id_waqi in cfg["estaciones"].items():
        try:
            if nombre not in estaciones:
                raise ValueError("no está en el catálogo")
            respuesta = leer(f"{cfg['url'].format(id=id_waqi)}?token={token}", TIEMPO_ESPERA)
            if respuesta.get("status") != "ok":
                raise ValueError(f"WAQI respondió {respuesta.get('status')!r}")
            datos = respuesta["data"]
            momento = datetime.fromisoformat(datos["time"]["iso"]).astimezone(zona)
            aqi = float(datos["iaqi"]["pm25"]["v"])
        except (OSError, ValueError, KeyError, TypeError) as error:
            # El mensaje nunca lleva la URL: tiene el token
            resumen.fallidas[nombre] = type(error).__name__ if isinstance(error, KeyError) else str(error)
            continue
        dia = dia_de_lectura_24h(momento, int(cfg["tolerancia_horas"]))
        if dia is None:
            resumen.fuera_de_hora += 1
            continue
        filas.append(
            {
                "estacion_id": estaciones[nombre].id,
                "fecha_hora": datetime.combine(dia, time(0), zona).astimezone(UTC),  # como el diario de SINCA
                "tipo": TipoMedicion.MP25,
                "valor": mp25_desde_aqi(aqi, cfg["tramos_aqi"]),
                "unidad": UNIDAD_POR_TIPO[TipoMedicion.MP25],
                "origen": OrigenMedicion.OBSERVADO,
                "calidad": CalidadDato.NO_VALIDADO,
            }
        )
    # Sin columnas que actualizar: si SINCA (u otra lectura) ya guardó ese día, se conserva
    claves = ["estacion_id", "tipo", "origen", "fecha_hora"]
    _insertar_o_actualizar(sesion, Medicion, filas, claves=claves, actualizar=[])
    sesion.commit()
    resumen.guardadas = len(filas)
    return resumen


def main() -> int:
    token = obtener_configuracion().waqi_token
    if not token:
        print("MP2,5 vía WAQI: sin WAQI_TOKEN, no se consulta.")
        return 0
    motor = crear_motor()
    try:
        with Session(motor) as sesion:
            resumen = correr_waqi(sesion, parametros_vigentes(sesion), token)
        print(resumen.texto())
        return 1 if resumen.fallidas else 0
    finally:
        motor.dispose()


if __name__ == "__main__":
    sys.exit(main())
