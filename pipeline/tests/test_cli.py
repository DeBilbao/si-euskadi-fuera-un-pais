"""Pruebas de la CLI."""

import pytest
from typer.testing import CliRunner

from sieuskadi import proceso
from sieuskadi.cli import app
from sieuskadi.proceso import EstadoIndicador, ResultadoActualizacion

runner = CliRunner()


def test_ayuda_lista_los_comandos() -> None:
    resultado = runner.invoke(app, ["--help"])
    assert resultado.exit_code == 0
    assert "verificar" in resultado.stdout
    assert "actualizar" in resultado.stdout


def test_verificar_con_id_desconocido_falla() -> None:
    resultado = runner.invoke(app, ["verificar", "--solo", "no_existe"])
    assert resultado.exit_code == 2
    assert "no_existe" in resultado.stdout + resultado.stderr


def test_actualizar_con_fecha_invalida_falla() -> None:
    resultado = runner.invoke(app, ["actualizar", "--fecha", "2026-13-40"])
    assert resultado.exit_code == 2
    assert "Fecha no válida" in resultado.stdout + resultado.stderr


def test_actualizar_sale_con_error_si_hay_errores(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        proceso,
        "actualizar",
        lambda **kwargs: ResultadoActualizacion(
            "2026-12-11", [EstadoIndicador("x", "error", "fallo")], None
        ),
    )
    resultado = runner.invoke(app, ["actualizar"])
    assert resultado.exit_code == 1
    assert "fallo" in resultado.stdout


def test_actualizar_termina_bien_si_hay_exportados(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        proceso,
        "actualizar",
        lambda **kwargs: ResultadoActualizacion(
            "2026-12-11", [EstadoIndicador("x", "exportado")], None
        ),
    )
    resultado = runner.invoke(app, ["actualizar"])
    assert resultado.exit_code == 0
    assert "exportado" in resultado.stdout
