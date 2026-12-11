"""Pruebas de la CLI."""

from typer.testing import CliRunner

from sieuskadi.cli import app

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


def test_actualizar_avisa_de_que_no_esta_implementado() -> None:
    resultado = runner.invoke(app, ["actualizar"])
    assert resultado.exit_code == 1
    assert "fase 2" in resultado.stdout
