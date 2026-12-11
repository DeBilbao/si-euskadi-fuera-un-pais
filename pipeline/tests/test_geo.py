"""Pruebas de la conversión de códigos geográficos."""

import pytest

from sieuskadi.geo import (
    es_agregado_eurostat,
    eurostat_a_iso3,
    gdl_a_iso3,
    iso3_a_eurostat,
    pais_de_geo,
    paises_mundo,
)


def test_conversiones_especiales() -> None:
    assert eurostat_a_iso3("EL") == "GRC"  # Grecia no es "GR" en Eurostat
    assert eurostat_a_iso3("UK") == "GBR"
    assert eurostat_a_iso3("ES") == "ESP"


def test_ida_y_vuelta() -> None:
    for codigo in ["EL", "ES", "SE"]:
        assert iso3_a_eurostat(eurostat_a_iso3(codigo)) == codigo


def test_gdl_traduce_kosovo() -> None:
    assert gdl_a_iso3("XKO") == "XKX"
    assert gdl_a_iso3("esp") == "ESP"
    assert gdl_a_iso3("FRA") == "FRA"


def test_un_agregado_no_se_convierte_en_pais() -> None:
    with pytest.raises(KeyError):
        eurostat_a_iso3("EU27_2020")


def test_agregados_reconocidos() -> None:
    assert es_agregado_eurostat("EU27_2020")
    assert es_agregado_eurostat("EA20")
    assert not es_agregado_eurostat("ES21")


def test_region_nuts_devuelve_su_pais() -> None:
    assert pais_de_geo("ES21") == "ESP"
    assert pais_de_geo("EL30") == "GRC"
    assert pais_de_geo("ES") == "ESP"


def test_region_de_un_agregado_falla() -> None:
    with pytest.raises(ValueError):
        pais_de_geo("EU27_2020")


def test_paises_mundo_excluye_agregados() -> None:
    metadatos = [
        {
            "id": "ESP",
            "name": "Spain",
            "region": {"id": "ECS", "value": "Europe & Central Asia"},
        },
        {"id": "GRC", "name": "Greece", "region": {"id": "ECS", "value": "Europe"}},
        {"id": "1A", "name": "Arab World", "region": {"id": "NA", "value": "Aggregates"}},
        {"id": "EUU", "name": "European Union", "region": {"id": "NA", "value": "Aggregates"}},
        {"id": "", "name": "Sin código", "region": {"id": "ECS", "value": "Europe"}},
    ]
    assert paises_mundo(metadatos) == {"ESP": "Spain", "GRC": "Greece"}
