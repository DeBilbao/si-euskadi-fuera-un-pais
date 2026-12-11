"""Pruebas de la exportación pública: JSON, CSV, resumen y manifiesto."""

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

POBLACION = {
    2023: {
        "ESP": 48_000_000,
        "FRA": 68_000_000,
        "DEU": 5_000_000,
        "PRT": 3_000_000,
    }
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
        "unidad_frase": {"es": "puntos", "eu": "puntu"},
        "nombre_valor": {"es": "una puntuación", "eu": "puntuazio bat"},
        "sentido": "mas_es_mejor",
        "decimales": 1,
        "ajuste": "ninguno",
        "universos": ["mundo"],
        "regional": {"fuente": "eurostat", "dataset": "regional"},
        "mundial": {"fuente": "worldbank", "indicador": "W"},
    }
    base.update(cambios)
    return base


def _resultados(
    indicador: dict[str, Any] | None = None,
) -> tuple[dict[str, ranking.ResultadoUniverso], dict[str, ranking.ResultadoUniverso]]:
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
    completo = ranking.construir_universo(
        indicador,
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "DEU", "PRT"},
        config_universos=UNIVERSOS,
        poblacion=POBLACION,
    )
    filtrado = ranking.construir_universo(
        indicador,
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "DEU", "PRT"},
        config_universos=UNIVERSOS,
        poblacion=POBLACION,
        tamano_parecido=True,
    )
    return {"mundo": completo}, {"mundo": filtrado}


def _construir(
    indicador: dict[str, Any] | None = None,
    serie: list[ranking.PuntoSerie] | None = None,
    *,
    actualizado: str | None = None,
) -> exportar.IndicadorModel:
    completo, filtrado = _resultados(indicador)
    return exportar.construir_indicador(
        indicador or _indicador(),
        completo,
        filtrado,
        {"completo": serie or [], "tamano_parecido": []},
        actualizado=actualizado,
    )


def test_construir_indicador_valida_el_esquema() -> None:
    modelo = _construir(actualizado="2026-12-11")

    assert modelo.id == "prueba"
    assert modelo.sentido == "mas_es_mejor"
    assert modelo.decimales == 1
    assert modelo.metodo_ajuste == "ninguno"
    assert modelo.actualizado == "2026-12-11"
    assert modelo.euskadi.anio == 2023
    assert modelo.euskadi.valor == 84.7
    assert modelo.euskadi.valor_original == 84.7
    assert modelo.euskadi.unidad_original.es == "puntos"
    assert modelo.euskadi.fuente == REGIONAL
    assert modelo.control_coherencia.estado == "ok"
    assert modelo.control_coherencia.anio == 2023
    assert modelo.universos["mundo"].completo.puesto == 2
    assert modelo.universos["mundo"].completo.total == 5
    assert modelo.universos["mundo"].completo.total == len(
        modelo.universos["mundo"].completo.paises
    )
    assert sum(pais.es_euskadi for pais in modelo.universos["mundo"].completo.paises) == 1
    assert modelo.universos["mundo"].completo.anterior.iso3 == "FRA"
    assert modelo.universos["mundo"].completo.siguiente.iso3 == "ESP"
    assert [vecino.iso3 for vecino in modelo.universos["mundo"].completo.empatados] == ["DEU"]
    assert modelo.universos["mundo"].completo.faltantes == []


def test_exporta_puesto_porcentaje_y_parecido() -> None:
    modelo = _construir()
    completo = modelo.universos["mundo"].completo

    assert {pais.iso3: pais.puesto for pais in completo.paises} == {
        "FRA": 1,
        "DEU": 2,
        "ES21": 2,
        "ESP": 4,
        "PRT": 4,
    }
    assert completo.porcentaje_por_detras == 50
    assert completo.posicion_pct == 50.0
    assert completo.posicion_espana_pct == 0.0
    assert completo.parecido is not None
    assert completo.parecido.iso3 == "DEU"


def test_el_filtro_de_tamano_se_exporta_calculado() -> None:
    modelo = _construir()

    completo = modelo.universos["mundo"].completo
    filtrado = modelo.universos["mundo"].tamano_parecido
    assert completo.total == 5
    assert filtrado.total < completo.total
    assert filtrado.total == len(filtrado.paises)
    assert {pais.iso3 for pais in filtrado.paises} == {"ESP", "DEU", "PRT", "ES21"}


def test_las_advertencias_aceptan_texto_o_lista() -> None:
    texto = _construir(_indicador(advertencias={"es": "Una", "eu": "Bat"}))
    lista = _construir(_indicador(advertencias={"es": ["Una", "Dos"], "eu": ["Bat", "Bi"]}))

    assert [advertencia.es for advertencia in texto.advertencias] == ["Una"]
    assert [advertencia.es for advertencia in lista.advertencias] == ["Una", "Dos"]
    assert [advertencia.eu for advertencia in lista.advertencias] == ["Bat", "Bi"]


def test_las_advertencias_descuadradas_fallan() -> None:
    with pytest.raises(ValueError, match="advertencias"):
        _construir(_indicador(advertencias={"es": ["Una", "Dos"], "eu": ["Bat"]}))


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
    modelo = _construir(_indicador(contrastes=[contraste]))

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
        exportar.construir_indicador(
            indicador,
            {"mundo": resultado},
            {"mundo": resultado},
            {"completo": [], "tamano_parecido": []},
        )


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
    modelo = exportar.construir_indicador(
        indicador,
        {"mundo": resultado},
        {"mundo": resultado},
        {"completo": [], "tamano_parecido": []},
    )
    assert modelo.control_coherencia.bloquea is False
    assert modelo.euskadi.valor == 62_500


def test_exportar_escribe_json_csv_manifiesto_resumen_y_paises(
    tmp_path: Path,
) -> None:
    completo, filtrado = _resultados()
    modelo = exportar.exportar_indicador(
        _indicador(),
        completo,
        filtrado,
        {"completo": [], "tamano_parecido": []},
        directorio=tmp_path,
        actualizado="2026-12-11",
    )

    ruta_json = tmp_path / "indicadores" / "prueba.json"
    ruta_csv = tmp_path / "indicadores" / "prueba.csv"
    assert ruta_json.exists()
    assert ruta_csv.exists()

    datos = json.loads(ruta_json.read_text(encoding="utf-8"))
    assert datos["id"] == "prueba"
    assert datos["decimales"] == 1
    assert datos["euskadi"]["valor"] == 84.7
    assert "completo" in datos["universos"]["mundo"]
    assert "tamano_parecido" in datos["universos"]["mundo"]
    assert "Indicador de prueba" in ruta_json.read_text(encoding="utf-8")

    with ruta_csv.open(encoding="utf-8") as fichero:
        filas = list(csv.DictReader(fichero))
    assert list(filas[0]) == [
        "variante",
        "universo",
        "iso3",
        "valor",
        "anio",
        "anio_sustituto",
        "puesto",
        "es_euskadi",
        "poblacion",
    ]
    assert len(filas) == 9  # 5 del ranking completo + 4 del filtrado
    por_clave = {(fila["variante"], fila["iso3"]): fila for fila in filas}
    assert por_clave[("completo", "ES21")]["puesto"] == "2"
    assert por_clave[("completo", "DEU")]["puesto"] == "2"
    assert por_clave[("completo", "ESP")]["puesto"] == "4"
    assert por_clave[("completo", "ES21")]["es_euskadi"] == "True"

    resumen = exportar.exportar_resumen([modelo], directorio=tmp_path, actualizado="2026-12-11")
    datos_resumen = json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))
    assert datos_resumen["indicadores"][0]["decimales"] == 1
    assert datos_resumen["indicadores"][0]["metodo_ajuste"] == "ninguno"
    assert datos_resumen["indicadores"][0]["unidad_original"]["es"] == "puntos"
    assert datos_resumen["indicadores"][0]["valor_original"] == 84.7
    resumen_mundo = datos_resumen["indicadores"][0]["universos"]["mundo"]["completo"]
    assert resumen_mundo["anio_paises"] == 2023
    assert resumen_mundo["sustitutos_paises"] == 0
    assert "tamano_parecido" in datos_resumen["indicadores"][0]["universos"]["mundo"]
    assert resumen.indicadores[0].id == "prueba"

    exportar.exportar_paises({"ESP": {"nombre": "Spain", "iso2": "ES"}}, directorio=tmp_path)
    datos_paises = json.loads((tmp_path / "paises.json").read_text(encoding="utf-8"))
    assert datos_paises["ESP"] == {"nombre": "Spain", "iso2": "ES"}

    manifiesto = exportar.exportar_manifest([modelo], directorio=tmp_path, actualizado="2026-12-11")
    datos_manifiesto = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert datos_manifiesto["version_metodo"] == exportar.VERSION_METODO
    assert datos_manifiesto["actualizado"] == "2026-12-11"
    assert datos_manifiesto["resumen"] == "resumen.json"
    assert datos_manifiesto["paises"] == "paises.json"
    assert datos_manifiesto["indicadores"][0]["decimales"] == 1
    assert datos_manifiesto["indicadores"][0]["archivo"] == "indicadores/prueba.json"
    assert datos_manifiesto["indicadores"][0]["csv"] == "indicadores/prueba.csv"
    assert manifiesto.indicadores[0].id == "prueba"


def test_serie_puesto_se_exporta() -> None:
    inicio = ranking.InicioSerie(anio=2022, total=10, total_reciente=10, umbral_pct=50)
    escalera = [
        ranking.Escalon(iso3="FRA", puesto=1, valor=85.0, es_euskadi=False),
        ranking.Escalon(iso3="ES21", puesto=2, valor=84.7, es_euskadi=True),
        ranking.Escalon(iso3="ESP", puesto=3, valor=84.0, es_euskadi=False),
    ]
    serie = [
        ranking.PuntoSerie(
            anio=2022,
            universo="mundo",
            puesto=3,
            total=10,
            porcentaje_por_detras=70,
            escalera=escalera,
            inicio=inicio,
        ),
        ranking.PuntoSerie(
            anio=2023,
            universo="mundo",
            puesto=2,
            total=10,
            porcentaje_por_detras=80,
            escalera=escalera,
            inicio=inicio,
        ),
    ]
    modelo = _construir(serie=serie)

    assert [punto.anio for punto in modelo.serie_puesto.completo] == [2022, 2023]
    assert modelo.serie_puesto.completo[-1].puesto == 2
    assert modelo.serie_puesto.completo[-1].porcentaje_por_detras == 80
    assert [escalon.iso3 for escalon in modelo.serie_puesto.completo[-1].escalera] == [
        "FRA",
        "ES21",
        "ESP",
    ]
    assert modelo.serie_puesto.inicio.completo["mundo"].anio == 2022
    assert modelo.serie_puesto.inicio.completo["mundo"].total_reciente == 10
    assert modelo.serie_puesto.tamano_parecido == []
    assert modelo.serie_puesto.inicio.tamano_parecido == {}
