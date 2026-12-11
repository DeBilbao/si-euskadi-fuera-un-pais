"""Pruebas de la exportación pública: JSON, CSV y manifiesto."""

import csv
import json
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from sieuskadi import exportar, ranking

REGIONAL = "eurostat:regional"
MUNDIAL = "worldbank:W"

UNIVERSOS = {
    "ue27": ["ESP", "FRA", "DEU"],
    "ocde": ["ESP", "FRA", "DEU"],
    "tamano_parecido": {"poblacion_min": 1_000_000, "poblacion_max": 10_000_000},
}


def _fila(geo: str, anio: int, valor: float, fuente: str) -> dict[str, Any]:
    return {
        "geo_iso3": geo,
        "anio": anio,
        "valor": valor,
        "estado": None,
        "fuente": fuente,
    }


def _tabla(filas: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(filas, columns=["geo_iso3", "anio", "valor", "estado", "fuente"])


def _indicador(**cambios: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "prueba",
        "nombre": {"es": "Indicador de prueba", "eu": "Proba adierazlea"},
        "unidad": {"es": "puntos", "eu": "puntu"},
        "sentido": "mas_es_mejor",
        "decimales": 1,
        "ajuste": "ninguno",
        "universos": ["mundo"],
        "regional": {"fuente": "eurostat", "dataset": "regional"},
        "mundial": {"fuente": "worldbank", "indicador": "W"},
    }
    base.update(cambios)
    return base


def _resultado(indicador: dict[str, Any] | None = None) -> ranking.ResultadoUniverso:
    indicador = indicador or _indicador()
    tabla = _tabla(
        [
            _fila("ES21", 2023, 84.7, REGIONAL),
            _fila("ESP", 2023, 84.0, REGIONAL),
            _fila("ESP", 2023, 84.0, MUNDIAL),
            _fila("FRA", 2023, 85.0, MUNDIAL),
            _fila("DEU", 2023, 84.7, MUNDIAL),
            _fila("PRT", 2023, 84.0, MUNDIAL),
        ]
    )
    return ranking.construir_universo(
        indicador,
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "DEU", "PRT"},
        config_universos=UNIVERSOS,
        poblacion={},
    )


def test_construir_indicador_valida_el_esquema() -> None:
    modelo = exportar.construir_indicador(
        _indicador(),
        {"mundo": _resultado()},
        actualizado="2026-12-11",
    )

    assert modelo.id == "prueba"
    assert modelo.sentido == "mas_es_mejor"
    assert modelo.metodo_ajuste == "ninguno"
    assert modelo.actualizado == "2026-12-11"
    assert modelo.euskadi.anio == 2023
    assert modelo.euskadi.valor == 84.7
    assert modelo.euskadi.valor_original == 84.7
    assert modelo.euskadi.fuente == REGIONAL
    assert modelo.control_coherencia.estado == "ok"
    assert modelo.control_coherencia.anio == 2023
    assert modelo.universos["mundo"].puesto == 2
    assert modelo.universos["mundo"].total == 5
    assert modelo.universos["mundo"].total == len(modelo.universos["mundo"].paises)
    assert sum(pais.es_euskadi for pais in modelo.universos["mundo"].paises) == 1
    assert modelo.universos["mundo"].anterior.iso3 == "FRA"
    assert modelo.universos["mundo"].siguiente.iso3 == "ESP"
    assert [vecino.iso3 for vecino in modelo.universos["mundo"].empatados] == ["DEU"]


def test_las_advertencias_aceptan_texto_o_lista() -> None:
    texto = exportar.construir_indicador(
        _indicador(advertencias={"es": "Una", "eu": "Bat"}),
        {"mundo": _resultado()},
    )
    lista = exportar.construir_indicador(
        _indicador(advertencias={"es": ["Una", "Dos"], "eu": ["Bat", "Bi"]}),
        {"mundo": _resultado()},
    )

    assert [advertencia.es for advertencia in texto.advertencias] == ["Una"]
    assert [advertencia.es for advertencia in lista.advertencias] == ["Una", "Dos"]
    assert [advertencia.eu for advertencia in lista.advertencias] == ["Bat", "Bi"]


def test_las_advertencias_descuadradas_fallan() -> None:
    with pytest.raises(ValueError, match="advertencias"):
        exportar.construir_indicador(
            _indicador(advertencias={"es": ["Una", "Dos"], "eu": ["Bat"]}),
            {"mundo": _resultado()},
        )


def test_los_contrastes_se_exportan() -> None:
    contraste = {
        "fuente": "Eustat",
        "anio": 2023,
        "valor": 0.948,
        "puesto": 12,
        "publicado": "2025-05-27",
        "consultado": "2026-12-11",
        "url": "https://example.org/nota",
        "nota": {"es": "Contraste", "eu": "Kontrastea"},
    }
    modelo = exportar.construir_indicador(
        _indicador(contrastes=[contraste]), {"mundo": _resultado()}
    )

    assert modelo.contrastes[0].fuente == "Eustat"
    assert modelo.contrastes[0].valor == 0.948
    assert modelo.contrastes[0].nota.es == "Contraste"


def test_un_bloqueo_no_se_exporta() -> None:
    indicador = _indicador()
    tabla = _tabla(
        [
            _fila("ES21", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 100.0, REGIONAL),
            _fila("ESP", 2023, 120.0, MUNDIAL),
            _fila("FRA", 2023, 110.0, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        indicador,
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )
    with pytest.raises(exportar.IndicadorBloqueado, match="coherencia"):
        exportar.construir_indicador(indicador, {"mundo": resultado})


def test_ratio_no_bloquea_aunque_la_coherencia_sea_alta() -> None:
    indicador = _indicador(ajuste="ratio", decimales=0)
    tabla = _tabla(
        [
            _fila("ES21", 2024, 125.0, REGIONAL),
            _fila("ESP", 2024, 100.0, REGIONAL),
            _fila("ESP", 2024, 50_000.0, MUNDIAL),
            _fila("FRA", 2024, 60_000.0, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        indicador,
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )
    modelo = exportar.construir_indicador(indicador, {"mundo": resultado})
    assert modelo.control_coherencia.bloquea is False
    assert modelo.euskadi.valor == 62_500


def test_exportar_escribe_json_csv_y_manifiesto(tmp_path: Path) -> None:
    modelo = exportar.exportar_indicador(
        _indicador(),
        {"mundo": _resultado()},
        directorio=tmp_path,
        actualizado="2026-12-11",
    )

    ruta_json = tmp_path / "indicadores" / "prueba.json"
    ruta_csv = tmp_path / "indicadores" / "prueba.csv"
    assert ruta_json.exists()
    assert ruta_csv.exists()

    datos = json.loads(ruta_json.read_text(encoding="utf-8"))
    assert datos["id"] == "prueba"
    assert datos["euskadi"]["valor"] == 84.7
    assert "Indicador de prueba" in ruta_json.read_text(encoding="utf-8")

    with ruta_csv.open(encoding="utf-8") as fichero:
        filas = list(csv.DictReader(fichero))
    assert list(filas[0]) == [
        "universo",
        "iso3",
        "valor",
        "anio",
        "anio_sustituto",
        "puesto",
        "es_euskadi",
        "poblacion",
    ]
    assert len(filas) == 5
    por_pais = {fila["iso3"]: fila for fila in filas}
    assert por_pais["ES21"]["puesto"] == "2"
    assert por_pais["DEU"]["puesto"] == "2"
    assert por_pais["ESP"]["puesto"] == "4"
    assert por_pais["ES21"]["es_euskadi"] == "True"

    manifiesto = exportar.exportar_manifest([modelo], directorio=tmp_path, actualizado="2026-12-11")
    datos_manifiesto = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert datos_manifiesto["version_metodo"] == exportar.VERSION_METODO
    assert datos_manifiesto["actualizado"] == "2026-12-11"
    assert datos_manifiesto["indicadores"][0]["archivo"] == "indicadores/prueba.json"
    assert datos_manifiesto["indicadores"][0]["csv"] == "indicadores/prueba.csv"
    assert manifiesto.indicadores[0].id == "prueba"


def test_serie_puesto_se_exporta() -> None:
    serie = [
        ranking.PuntoSerie(anio=2022, universo="mundo", puesto=3, total=10),
        ranking.PuntoSerie(anio=2023, universo="mundo", puesto=2, total=10),
    ]
    modelo = exportar.construir_indicador(_indicador(), {"mundo": _resultado()}, serie)

    assert [punto.anio for punto in modelo.serie_puesto] == [2022, 2023]
    assert modelo.serie_puesto[-1].puesto == 2
