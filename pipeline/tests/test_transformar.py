"""Pruebas de la transformación a tabla larga (sin red: se simulan las fuentes)."""

from typing import Any

import pandas as pd
import pytest

from sieuskadi import transformar

INDICADOR_EUROSTAT_BANCO = {
    "id": "prueba",
    "regional": {
        "fuente": "eurostat",
        "dataset": "demo_r_mlifexp",
        "filtros": {"sex": "T"},
    },
    "mundial": {"fuente": "worldbank", "indicador": "SP.DYN.LE00.IN"},
}


def _jsonstat(
    geos: list[str],
    anios: list[int],
    valores: dict[tuple[str, int], tuple[float | None, str | None]],
) -> dict[str, Any]:
    """JSON-stat mínimo con dimensiones `geo` y `time`."""
    indice_geo = {codigo: posicion for posicion, codigo in enumerate(geos)}
    indice_anio = {str(anio): posicion for posicion, anio in enumerate(anios)}
    value: dict[str, float] = {}
    status: dict[str, str] = {}
    for (codigo, anio), (valor, estado) in valores.items():
        posicion = indice_geo[codigo] * len(anios) + indice_anio[str(anio)]
        if valor is not None:
            value[str(posicion)] = valor
        if estado:
            status[str(posicion)] = estado
    return {
        "id": ["geo", "time"],
        "size": [len(geos), len(anios)],
        "dimension": {
            "geo": {"category": {"index": indice_geo}},
            "time": {"category": {"index": indice_anio}},
        },
        "value": value,
        "status": status,
    }


def test_eurostat_regional_y_banco_mundial_a_tabla_larga(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    datos = _jsonstat(
        ["ES", "ES21"],
        [2024],
        {("ES21", 2024): (84.7, None), ("ES", 2024): (84.0, "p")},
    )
    monkeypatch.setattr(
        transformar.eurostat, "consulta", lambda dataset, filtros, refrescar=False: datos
    )
    monkeypatch.setattr(
        transformar.worldbank,
        "serie",
        lambda indicador, refrescar=False: [
            {"iso3": "ESP", "anio": 2024, "valor": 83.9, "estado": None},
            {"iso3": "FRA", "anio": 2024, "valor": 83.2, "estado": None},
            {"iso3": "WLD", "anio": 2024, "valor": 73.0, "estado": None},
        ],
    )
    monkeypatch.setattr(
        transformar.worldbank,
        "metadatos_paises",
        lambda refrescar=False: {"ESP": "Spain", "FRA": "France"},
    )

    tabla = transformar.transformar_indicador(INDICADOR_EUROSTAT_BANCO)

    assert list(tabla.columns) == transformar.COLUMNAS
    assert len(tabla) == 4
    assert set(tabla["geo_iso3"]) == {"ES21", "ESP", "FRA"}
    assert "WLD" not in set(tabla["geo_iso3"])
    euskadi = tabla[tabla["geo_iso3"] == "ES21"].iloc[0]
    assert euskadi["valor"] == 84.7
    assert euskadi["fuente"] == "eurostat:demo_r_mlifexp"
    espana_regional = tabla[tabla["fuente"] == "eurostat:demo_r_mlifexp"]
    assert espana_regional[espana_regional["geo_iso3"] == "ESP"].iloc[0]["estado"] == "p"
    espana_mundial = tabla[tabla["fuente"] == "worldbank:SP.DYN.LE00.IN"]
    assert espana_mundial[espana_mundial["geo_iso3"] == "ESP"].iloc[0]["valor"] == 83.9


def test_eurostat_mundial_descarta_agregados(monkeypatch: pytest.MonkeyPatch) -> None:
    datos = _jsonstat(
        ["ES", "FR", "EU27_2020", "EL"],
        [2024],
        {
            ("ES", 2024): (1.0, None),
            ("FR", 2024): (2.0, None),
            ("EU27_2020", 2024): (3.0, None),
            ("EL", 2024): (4.0, None),
        },
    )
    monkeypatch.setattr(
        transformar.eurostat, "consulta", lambda dataset, filtros, refrescar=False: datos
    )

    filas = transformar._eurostat_mundial(
        {"fuente": "eurostat", "dataset": "prueba", "filtros": {}}, refrescar=False
    )

    assert {fila["geo_iso3"] for fila in filas} == {"ESP", "FRA", "GRC"}


def test_banco_mundial_descarta_agregados(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        transformar.worldbank,
        "serie",
        lambda indicador, refrescar=False: [
            {"iso3": "ESP", "anio": 2024, "valor": 1.0, "estado": None},
            {"iso3": "EAS", "anio": 2024, "valor": 2.0, "estado": None},
        ],
    )
    monkeypatch.setattr(
        transformar.worldbank,
        "metadatos_paises",
        lambda refrescar=False: {"ESP": "Spain"},
    )

    filas = transformar._worldbank(
        {"fuente": "worldbank", "indicador": "SP.POP.TOTL"}, refrescar=False
    )

    assert [fila["geo_iso3"] for fila in filas] == ["ESP"]


def test_gdl_usa_euskadi_subnacional_y_espana_nacional(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    euskadi = pd.DataFrame(
        {
            "gdlcode": ["ESPr104", "ESPr104"],
            "year": [2022, 2023],
            "shdi": [0.940, 0.947],
        }
    )
    espana = pd.DataFrame({"year": [2023], "shdi": [0.918]})
    nacional = pd.DataFrame(
        {
            "isocode3": ["ESP", "FRA", "ESP"],
            "gdlcode": ["ESPt", "FRAt", "ESPt"],
            "level": ["National", "National", "Subnat"],
            "year": [2023, 2023, 2023],
            "shdi": [0.918, 0.910, 0.950],
        }
    )
    monkeypatch.setattr(transformar.gdl, "serie_subnacional", lambda gdlcode: euskadi)
    monkeypatch.setattr(transformar.gdl, "serie_nacional", lambda iso3: espana)
    monkeypatch.setattr(transformar.gdl, "cargar", lambda: nacional)

    indicador = {
        "id": "idh",
        "regional": {"fuente": "globaldatalab_shdi"},
        "mundial": {"fuente": "globaldatalab_shdi"},
    }
    tabla = transformar.transformar_indicador(indicador)

    assert list(tabla.columns) == transformar.COLUMNAS
    assert len(tabla) == 4  # Euskadi 2022 y 2023, España 2023 y Francia 2023
    assert len(tabla[tabla["geo_iso3"] == "ES21"]) == 2
    assert len(tabla[tabla["geo_iso3"] == "ESP"]) == 1
    assert len(tabla[tabla["geo_iso3"] == "FRA"]) == 1
    assert set(tabla["fuente"]) == {"gdl:shdi"}
    assert tabla[tabla["geo_iso3"] == "ES21"].iloc[-1]["valor"] == 0.947


def test_gdl_traduce_kosovo_a_iso3(monkeypatch: pytest.MonkeyPatch) -> None:
    nacional = pd.DataFrame(
        {
            "isocode3": ["XKO"],
            "gdlcode": ["XKOt"],
            "level": ["National"],
            "year": [2023],
            "shdi": [0.797],
        }
    )
    monkeypatch.setattr(transformar.gdl, "cargar", lambda: nacional)

    filas = transformar._gdl_mundial({"fuente": "globaldatalab_shdi"}, refrescar=False)

    assert [fila["geo_iso3"] for fila in filas] == ["XKX"]


def test_los_huecos_no_entran_en_la_tabla(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        transformar.worldbank,
        "serie",
        lambda indicador, refrescar=False: [
            {"iso3": "ESP", "anio": 2024, "valor": None, "estado": None},
            {"iso3": "ESP", "anio": 2023, "valor": 1.0, "estado": None},
        ],
    )
    monkeypatch.setattr(
        transformar.worldbank,
        "metadatos_paises",
        lambda refrescar=False: {"ESP": "Spain"},
    )
    indicador = {
        "id": "prueba",
        "regional": {"fuente": "worldbank", "indicador": "SP.POP.TOTL"},
        "mundial": {"fuente": "worldbank", "indicador": "SP.POP.TOTL"},
    }

    tabla = transformar.transformar_indicador(indicador)

    assert tabla["anio"].tolist() == [2023]


def test_fuente_desconocida_falla() -> None:
    indicador = {
        "id": "prueba",
        "regional": {"fuente": "desconocida"},
        "mundial": {"fuente": "desconocida"},
    }
    with pytest.raises(ValueError, match="no soportada"):
        transformar.transformar_indicador(indicador)
