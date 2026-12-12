from datetime import date

from app.recordatorios import recordatorios_para

FECHA = date(2026, 12, 1)


def de(apoderado, recordatorios):
    return [r for r in recordatorios if r["apoderado"] == apoderado]


def test_cuota_vencida_recibe_recordatorio(conn):
    recordatorios = de("Felipe Araya", recordatorios_para(conn, FECHA))

    assert len(recordatorios) == 1
    assert recordatorios[0]["tipo"] == "vencida"
    assert recordatorios[0]["link_pago"] == "https://pagos.toku.example/cordillera-azul-puente-alto"


def test_cuota_pagada_no_recibe_recordatorio(conn):
    assert de("Sofía Herrera", recordatorios_para(conn, FECHA)) == []



def test_cargo_automatico_en_proceso_no_recibe_recordatorio(conn):
    # Cargo automático lanzado el viernes 27 de noviembre: al martes 1 van 2 días hábiles.
    assert de("Paula Muñoz", recordatorios_para(conn, FECHA)) == []


def test_en_proceso_justo_en_el_limite_no_recibe_recordatorio(conn):
    # Al miércoles 2 de diciembre van 3 días hábiles: todavía no son más de 3.
    assert de("Paula Muñoz", recordatorios_para(conn, date(2026, 12, 2))) == []


def test_en_proceso_trabado_vuelve_a_recibir_recordatorio(conn):
    # Al jueves 3 de diciembre van 4 días hábiles sin que el banco confirme el cargo.
    recordatorios = de("Paula Muñoz", recordatorios_para(conn, date(2026, 12, 3)))

    assert len(recordatorios) == 1
    assert recordatorios[0]["cuota_id"] == 29
    assert recordatorios[0]["tipo"] == "por_vencer"


def test_cuota_anulada_no_recibe_recordatorio(conn):
    assert de("Andrea Lagos", recordatorios_para(conn, FECHA)) == []


def test_pendiente_con_cargo_rechazado_sigue_recibiendo_recordatorio(conn):
    # El cargo automático de noviembre fue rechazado por fondos insuficientes.
    recordatorios = de("Luis Vidal", recordatorios_para(conn, FECHA))

    assert [r["cuota_id"] for r in recordatorios] == [18]
    assert recordatorios[0]["tipo"] == "vencida"