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

AVISOS_REALES = comprobacion._avisos_dimensiones


@pytest.fixture(autouse=True)
def sin_avisos_de_dimensiones(monkeypatch: pytest.MonkeyPatch) -> None:
    """Aísla las pruebas de red: el aviso de dimensiones se prueba aparte."""
    monkeypatch.setattr(comprobacion, "_avisos_dimensiones", lambda *args, **kwargs: None)


def test_aviso_de_dimension_sin_fijar(monkeypatch: pytest.MonkeyPatch) -> None:
    datos = {
        "id": ["unit", "geo", "time"],
        "size": [2, 2, 1],
        "dimension": {
            "unit": {"category": {"index": {"NR": 0, "YR": 1}, "label": {}}},
            "geo": {"category": {"index": {"ES": 0, "ES21": 1}, "label": {}}},
            "time": {"category": {"index": {"2024": 0}, "label": {}}},
        },
        "value": {"0": 1.1, "1": 1.1, "2": 1.1, "3": 1.1},
    }
    monkeypatch.setattr(
        comprobacion.eurostat, "consulta", lambda dataset, filtros, refrescar=False: datos
    )
    resultado = Resultado(id="x", regional="a", mundial="b")
    AVISOS_REALES(INDICADOR, resultado)
    assert any("unit(2)" in aviso for aviso in resultado.avisos)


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
        lambda fuente, geo, refrescar: {"ES21": (2024, 84.7), "ES": (2024, 84.0)},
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
        lambda fuente, geo, refrescar: {"ES": (2024, 84.0)},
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


def _serie_por_dataset(valores: dict[str, dict[str, tuple[int, float]]]):
    def serie(fuente, geo, refrescar):
        return valores[fuente["dataset"]]

    return serie


def test_aviso_de_coherencia_si_las_dos_espana_difieren(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un filtro mal puesto en la fuente mundial se detecta por el desnivel con España."""
    indicador = {
        "id": "x",
        "regional": {"fuente": "eurostat", "dataset": "regional"},
        "mundial": {"fuente": "eurostat", "dataset": "mundial"},
    }
    monkeypatch.setattr(
        comprobacion,
        "_eurostat_serie",
        _serie_por_dataset(
            {
                "regional": {"ES21": (2025, 58.2), "ES": (2025, 42.4)},
                "mundial": {"ES": (2025, 14.9)},
            }
        ),
    )

    resultado = comprobacion.verificar_indicador(indicador)
    assert resultado.estado == OK
    assert any("184.6" in aviso for aviso in resultado.avisos)


def test_sin_aviso_cuando_la_coherencia_no_aplica(monkeypatch: pytest.MonkeyPatch) -> None:
    indicador = {
        "id": "x",
        "regional": {"fuente": "eurostat", "dataset": "regional"},
        "mundial": {"fuente": "eurostat", "dataset": "mundial"},
        "coherencia": {"no_aplica": True},
    }
    monkeypatch.setattr(
        comprobacion,
        "_eurostat_serie",
        _serie_por_dataset(
            {
                "regional": {"ES21": (2025, 58.2), "ES": (2025, 42.4)},
                "mundial": {"ES": (2025, 14.9)},
            }
        ),
    )

    assert comprobacion.verificar_indicador(indicador).avisos == []


def test_sin_aviso_cuando_el_dataset_es_el_mismo(monkeypatch: pytest.MonkeyPatch) -> None:
    indicador = {
        "id": "x",
        "regional": {"fuente": "eurostat", "dataset": "mismo"},
        "mundial": {"fuente": "eurostat", "dataset": "mismo"},
    }
    monkeypatch.setattr(
        comprobacion,
        "_eurostat_serie",
        _serie_por_dataset({"mismo": {"ES21": (2025, 58.2), "ES": (2025, 42.4)}}),
    )

    assert comprobacion.verificar_indicador(indicador).avisos == []


def test_formatear_incluye_todas_las_columnas() -> None:
    tabla = comprobacion.formatear([Resultado(id="x", regional="a", mundial="b")])
    assert "indicador" in tabla
    assert "ES21" in tabla
    assert "x" in tabla
