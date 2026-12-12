from datetime import date

from app.recordatorios import recordatorios_para

FECHA = date(2026, 12, 1)


def de(apoderado, recordatorios):
    return [r for r in recordatorios if r["apoderado"] == apoderado]


def test_un_solo_recordatorio_por_apoderado_y_colegio(conn):
    recordatorios = recordatorios_para(conn, FECHA)

    claves = [(r["apoderado_id"], r["colegio"]) for r in recordatorios]
    assert len(claves) == len(set(claves))


def test_hermanos_del_mismo_colegio_van_en_un_solo_recordatorio(conn):
    # Joaquín y Antonia Pino estudian en Maipú.
    recordatorios = de("Jorge Pino", recordatorios_para(conn, FECHA))

    assert len(recordatorios) == 1
    assert recordatorios[0]["remitente"] == "Colegio Cordillera Azul Maipú"
    assert [c["alumno"] for c in recordatorios[0]["cuotas"]] == ["Antonia Pino", "Joaquín Pino"]


def test_hijos_en_distintos_colegios_reciben_un_recordatorio_por_colegio(conn):
    # Martina y Lucas Soto estudian en La Florida; Emilia Soto, en Ñuñoa.
    recordatorios = de("Rodrigo Soto", recordatorios_para(conn, FECHA))

    assert {r["colegio"]: [c["alumno"] for c in r["cuotas"]] for r in recordatorios} == {
        "Cordillera Azul La Florida": ["Lucas Soto", "Martina Soto"],
        "Cordillera Azul Ñuñoa": ["Emilia Soto"],
    }
    assert {r["link_pago"] for r in recordatorios} == {
        "https://pagos.toku.example/cordillera-azul-la-florida",
        "https://pagos.toku.example/cordillera-azul-nunoa",
    }


def test_recordatorio_con_cuotas_vencida_y_por_vencer_es_vencido(conn):
    # Al viernes 18 de diciembre el cargo de noviembre sigue sin confirmarse y la cuota de diciembre vence el domingo 20.
    recordatorios = de("Marcela Díaz", recordatorios_para(conn, date(2026, 12, 18)))

    assert len(recordatorios) == 1
    assert [c["tipo"] for c in recordatorios[0]["cuotas"]] == ["vencida", "por_vencer"]
    assert recordatorios[0]["tipo"] == "vencida"