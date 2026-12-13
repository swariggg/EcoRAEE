"""Los dos motores (SQL Server en local, PostgreSQL en AWS) comparten el mismo código de la API.

Estas pruebas no necesitan base de datos: revisan la traducción de las consultas a PostgreSQL y la lectura de la
configuración. Las pruebas de integración completas se ejecutan contra cada motor cambiando DB_ENGINE.
"""
import importlib

import pytest

from ecoraee_comun import db


def t(sql: str) -> str:
    return db._traducir(sql)


def test_marcadores_y_porcentajes():
    assert t("SELECT * FROM x WHERE a = ? AND b LIKE ?") == "SELECT * FROM x WHERE a = %s AND b ILIKE %s"
    assert t("SELECT '%' AS u WHERE a = ?") == "SELECT '%%' AS u WHERE a = %s"      # un % literal no se confunde con un marcador


def test_procedimientos_se_llaman_con_call():
    assert t("EXEC sp_cerrar_trazabilidad ?, ?") == "CALL sp_cerrar_trazabilidad(%s, %s)"
    assert t("EXEC sp_calcular_indicadores ?") == "CALL sp_calcular_indicadores(%s)"


def test_funciones_de_sql_server():
    assert t("SELECT ISNULL(SUM(peso_kg), 0), LEN(id) FROM d") == "SELECT COALESCE(SUM(peso_kg), 0), LENGTH(id) FROM d"
    assert t("SELECT DB_NAME() AS base, @@VERSION AS version") == "SELECT current_database() AS base, version() AS version"


def test_columnas_bit_pasan_a_booleanas():
    assert t("WHERE u.activo = 1 AND v.en_corte_minimo = 1") == "WHERE u.activo = TRUE AND v.en_corte_minimo = TRUE"
    assert t("UPDATE usuario SET activo = 0 WHERE id_usuario = ?") == "UPDATE usuario SET activo = FALSE WHERE id_usuario = %s"
    assert t("WHERE capacidad = 10") == "WHERE capacidad = 10"                      # otras columnas no se tocan


def test_motor_invalido_se_rechaza(monkeypatch):
    from ecoraee_comun import config
    monkeypatch.setenv("DB_ENGINE", "oracle")
    with pytest.raises(RuntimeError):
        importlib.reload(config)
    monkeypatch.delenv("DB_ENGINE")
    importlib.reload(config)


def test_postgres_cambia_puerto_y_nombre_por_defecto(monkeypatch):
    from ecoraee_comun import config
    monkeypatch.setenv("DB_ENGINE", "postgres")
    monkeypatch.delenv("DB_NAME", raising=False)
    monkeypatch.delenv("DB_PORT", raising=False)
    importlib.reload(config)
    assert (config.DB_PORT, config.DB_NAME) == (5432, "ecoraee")
    monkeypatch.delenv("DB_ENGINE")
    importlib.reload(config)
