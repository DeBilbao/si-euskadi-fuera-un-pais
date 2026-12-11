"""Pruebas de `sieuskadi verificar` (sin red: se simulan las fuentes)."""

import httpx
import pytest

from sieuskadi import verificar as comprobacion
from sieuskadi.verificar import ERROR, OK, SIN_EUSKADI, Resultado

INDICADOR = {
    "id": "prueba",
    "regional": {"fuente": "eurostat", "dataset": "demo_r_mlifexp", "filtros": {"sex": "T"}},
    "mundial": {"fuente": "worldbank", "indicador": "SP.DYN.LE00.IN"},
}


def test_anio_comun_es_el_minimo_de_las_tres_series() -> None:
    resultado = Resultado(
        id="x",
        regional="a",
        mundial="b",
        anio_euskadi=2024,
        anio_espana_regional=2024,
        anio_espana_mundial=2022,
    )
    assert resultado.anio_comun == 2022


def test_anio_comun_necesita_las_tres_series() -> None:
    resultado = Resultado(id="x", regional="a", mundial="b", anio_euskadi=2024)
    assert resultado.anio_comun is None


def test_verificar_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        comprobacion,
        "_eurostat_serie",
        lambda fuente, geo, refrescar: {"ES21": 2024, "ES": 2024},
    )
    monkeypatch.setattr(comprobacion.worldbank, "serie", lambda indicador, refrescar=False: [])
    monkeypatch.setattr(comprobacion.worldbank, "solo_pais", lambda serie, iso3: [])
    monkeypatch.setattr(comprobacion.worldbank, "ultimo_anio", lambda serie: 2024)

    resultado = comprobacion.verificar_indicador(INDICADOR)
    assert resultado.estado == OK
    assert resultado.anio_comun == 2024


def test_verificar_sin_euskadi(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        comprobacion,
        "_eurostat_serie",
        lambda fuente, geo, refrescar: {"ES": 2024},
    )
    monkeypatch.setattr(comprobacion.worldbank, "serie", lambda indicador, refrescar=False: [])
    monkeypatch.setattr(comprobacion.worldbank, "solo_pais", lambda serie, iso3: [])
    monkeypatch.setattr(comprobacion.worldbank, "ultimo_anio", lambda serie: 2024)

    resultado = comprobacion.verificar_indicador(INDICADOR)
    assert resultado.estado == SIN_EUSKADI
    assert "ES21" in resultado.detalle


def test_verificar_error_http(monkeypatch: pytest.MonkeyPatch) -> None:
    def falla(fuente, geo, refrescar):
        peticion = httpx.Request("GET", "https://ec.europa.eu/eurostat/api/x/dataset")
        respuesta = httpx.Response(400, request=peticion)
        raise httpx.HTTPStatusError("400", request=peticion, response=respuesta)

    monkeypatch.setattr(comprobacion, "_eurostat_serie", falla)

    resultado = comprobacion.verificar_indicador(INDICADOR)
    assert resultado.estado == ERROR
    assert "HTTP 400" in resultado.detalle


def test_formatear_incluye_todas_las_columnas() -> None:
    tabla = comprobacion.formatear([Resultado(id="x", regional="a", mundial="b")])
    assert "indicador" in tabla
    assert "ES21" in tabla
    assert "x" in tabla
