"""Pruebas del esqueleto de la CLI (fase 0)."""

from typer.testing import CliRunner

from sieuskadi.cli import app

runner = CliRunner()


def test_ayuda_lista_los_comandos() -> None:
    resultado = runner.invoke(app, ["--help"])
    assert resultado.exit_code == 0
    assert "verificar" in resultado.stdout
    assert "actualizar" in resultado.stdout


def test_verificar_avisa_de_que_no_esta_implementado() -> None:
    resultado = runner.invoke(app, ["verificar"])
    assert resultado.exit_code == 1
    assert "fase 1" in resultado.stdout


def test_actualizar_avisa_de_que_no_esta_implementado() -> None:
    resultado = runner.invoke(app, ["actualizar"])
    assert resultado.exit_code == 1
    assert "fase 2" in resultado.stdout
