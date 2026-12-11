"""Contraste del lector JSON-stat con las respuestas reales de las fuentes.

Los *fixtures* son respuestas reales de las APIs, recortadas con los filtros del
proyecto (no hay ninguna cifra escrita a mano). Para dos indicadores se guarda
además la misma consulta en SDMX-CSV, que Eurostat sirve por otra vía: comparar
ambas serializaciones comprueba que el lector no descoloca el vector plano.
"""

import csv
import json
from pathlib import Path

from sieuskadi.fuentes import eurostat, worldbank

FIXTURES = Path(__file__).parent / "fixtures"
EUROSTAT = FIXTURES / "eurostat"
BANCO_MUNDIAL = FIXTURES / "worldbank"


def _jsonstat(nombre: str) -> dict:
    return json.loads((EUROSTAT / nombre).read_text(encoding="utf-8"))


def _sdmx(nombre: str) -> dict[tuple[str, int], tuple[float, str | None]]:
    with (EUROSTAT / nombre).open(encoding="utf-8") as fichero:
        filas = list(csv.DictReader(fichero))
    return {
        (fila["geo"], int(fila["TIME_PERIOD"])): (
            float(fila["OBS_VALUE"]),
            fila["OBS_FLAG"] or None,
        )
        for fila in filas
        if fila["OBS_VALUE"]
    }


def _lector(datos: dict, desde: int) -> dict[tuple[str, int], tuple[float, str | None]]:
    return {
        (str(fila["geo"]), int(fila["time"])): (float(fila["valor"]), fila["estado"])
        for fila in eurostat.filas(datos)
        if int(fila["time"]) >= desde
    }


def test_esperanza_de_vida_coincide_con_sdmx_csv() -> None:
    datos = _jsonstat("demo_r_mlifexp.json")
    assert _lector(datos, 2015) == _sdmx("demo_r_mlifexp.sdmx.csv")


def test_tasa_de_paro_coincide_con_sdmx_csv() -> None:
    datos = _jsonstat("lfst_r_lfu3rt.json")
    assert _lector(datos, 2015) == _sdmx("lfst_r_lfu3rt.sdmx.csv")


def test_ultimos_valores_de_la_esperanza_de_vida() -> None:
    datos = _jsonstat("demo_r_mlifexp.json")
    assert eurostat.ultimo_anio(datos, "ES21") == 2024
    assert eurostat.valor(datos, "ES21", 2024)["valor"] == 84.7
    assert eurostat.valor(datos, "ES", 2024)["valor"] == 84.0


def test_ultimos_valores_de_la_tasa_de_paro() -> None:
    datos = _jsonstat("lfst_r_lfu3rt.json")
    assert eurostat.ultimo_anio(datos, "ES21") == 2025
    assert eurostat.valor(datos, "ES21", 2025)["valor"] == 7.3
    assert eurostat.valor(datos, "ES", 2025)["valor"] == 10.5
    assert eurostat.valor(datos, "ES21", 2025)["estado"] == "d"


def test_banco_mundial_esperanza_de_vida() -> None:
    payload = json.loads((BANCO_MUNDIAL / "SP.DYN.LE00.IN.json").read_text(encoding="utf-8"))
    _, registros = worldbank._extraer(payload)
    serie = [worldbank._fila(registro) for registro in registros]
    espana = worldbank.solo_pais(serie, "ESP")
    assert worldbank.ultimo_anio(espana) == 2024
    assert round(worldbank.valor_en(espana, 2024) or 0, 1) == 83.9
