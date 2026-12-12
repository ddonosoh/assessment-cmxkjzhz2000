"""Recordatorios de pago que reciben los apoderados por correo."""

import sqlite3
from datetime import date, timedelta
from app.calendario import dias_habiles_entre

AVISO_PREVIO = timedelta(days=3)
ATRASO_MAXIMO = timedelta(days=30)

ESPERA_CARGO_AUTOMATICO = 3

CONSULTA = """
    SELECT c.id AS cuota_id,
           ap.id AS apoderado_id,
           ap.nombre AS apoderado,
           ap.email,
           al.nombre AS alumno,
           co.id AS colegio_id,
           co.nombre AS colegio,
           co.remitente,
           co.link_pago,
           c.periodo,
           c.monto_clp,
           c.vencimiento,
           c.estado,
           c.en_proceso_desde
      FROM cuotas c
      JOIN alumnos al ON al.id = c.alumno_id
      JOIN apoderados ap ON ap.id = al.apoderado_id
      JOIN colegios co ON co.id = al.colegio_id
     WHERE c.estado IN ('pendiente', 'en_proceso')
       AND c.vencimiento BETWEEN ? AND ?
     ORDER BY ap.nombre, ap.id, co.nombre, c.vencimiento, al.nombre
"""


CAMPOS_CUOTA = ("cuota_id", "alumno", "periodo", "monto_clp", "vencimiento", "tipo")


def recordatorios_para(conn: sqlite3.Connection, fecha: date) -> list[dict]:
    """Recordatorios que salen en `fecha`: uno por apoderado y colegio, con las
    cuotas que vencen en los próximos tres días o que llevan entre 1 y 30 días
    vencidas. Cada colegio es una cuenta Toku con su remitente y link de pago."""
    recordatorios = {}
    for cuota in _cuotas_a_recordar(conn, fecha):
        recordatorio = recordatorios.setdefault((cuota["apoderado_id"], cuota["colegio_id"]), {
            "apoderado_id": cuota["apoderado_id"],
            "apoderado": cuota["apoderado"],
            "email": cuota["email"],
            "colegio": cuota["colegio"],
            "remitente": cuota["remitente"],
            "link_pago": cuota["link_pago"],
            "tipo": "por_vencer",
            "cuotas": [],
        })
        recordatorio["cuotas"].append({campo: cuota[campo] for campo in CAMPOS_CUOTA})
        if cuota["tipo"] == "vencida":
            recordatorio["tipo"] = "vencida"
    return list(recordatorios.values())


def _cuotas_a_recordar(conn: sqlite3.Connection, fecha: date) -> list[dict]:
    filas = conn.execute(CONSULTA, (fecha - ATRASO_MAXIMO, fecha + AVISO_PREVIO))
    return [
        {**dict(fila), "tipo": "por_vencer" if fila["vencimiento"] >= fecha else "vencida"}
        for fila in filas
        if _se_recuerda(fila, fecha)
    ]


def _se_recuerda(fila: sqlite3.Row, fecha: date) -> bool:
    if fila["estado"] == "pendiente":
        return True

    desde = fila["en_proceso_desde"]
    if desde is None:
        return True
    return dias_habiles_entre(desde, fecha) > ESPERA_CARGO_AUTOMATICO
