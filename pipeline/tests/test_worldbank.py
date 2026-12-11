"""Pruebas del cliente del Banco Mundial (sin red: se simula la caché)."""

import json
from pathlib import Path

import pytest

from sieuskadi.fuentes import worldbank


def _registro(iso3: str, anio: int, valor: float | None, estado: str = "") -> dict[str, object]:
    return {
        "indicator": {"id": "SP.DYN.LE00.IN", "value": "Life expectancy"},
        "country": {"id": iso3[:2], "value": "País"},
        "countryiso3code": iso3,
        "date": str(anio),
        "value": valor,
        "obs_status": estado,
    }


def test_extraer_acepta_datos_nulos() -> None:
    metadatos, datos = worldbank._extraer([{"pages": 1}, None])
    assert metadatos["pages"] == 1
    assert datos == []


def test_extraer_rechaza_otra_forma() -> None:
    with pytest.raises(ValueError):
        worldbank._extraer({"mensaje": "error"})


def test_fila_normaliza_valores_y_estado() -> None:
    assert worldbank._fila(_registro("ESP", 2024, 83.9)) == {
        "iso3": "ESP",
        "anio": 2024,
        "valor": 83.9,
        "estado": None,
    }
    assert worldbank._fila(_registro("ESP", 2023, None))["valor"] is None
    assert worldbank._fila(_registro("ESP", 2023, 83.1, "p"))["estado"] == "p"


def test_serie_recorre_todas_las_paginas(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Dos páginas: la primera anuncia `pages=2` y la segunda trae el resto."""
    paginas = {
        1: [{"pages": 2}, [_registro("ESP", 2024, 83.9), _registro("FRA", 2024, 83.2)]],
        2: [{"pages": 2}, [_registro("ESP", 2023, 83.4)]],
    }
    pedidas: list[int] = []

    def falso_descargar(url: str, relativa: str, *, params: dict, refrescar: bool = False) -> Path:
        pagina = int(params["page"])
        pedidas.append(pagina)
        destino = tmp_path / relativa.replace("/", "_")
        destino.write_text(json.dumps(paginas[pagina]), encoding="utf-8")
        return destino

    monkeypatch.setattr(worldbank, "descargar", falso_descargar)

    serie = worldbank.serie("SP.DYN.LE00.IN")
    assert pedidas == [1, 2]
    assert len(serie) == 3
    assert worldbank.solo_pais(serie, "ESP") == [
        {"iso3": "ESP", "anio": 2024, "valor": 83.9, "estado": None},
        {"iso3": "ESP", "anio": 2023, "valor": 83.4, "estado": None},
    ]


def test_metadatos_paises_excluye_agregados(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El endpoint de países devuelve `[metadatos, países]`: hay que quedarse con los países."""
    payload = [
        {"page": 1, "pages": 1, "per_page": "400", "total": 3},
        [
            {"id": "ESP", "name": "Spain", "region": {"id": "ECS", "value": "Europe"}},
            {"id": "1A", "name": "Arab World", "region": {"id": "NA", "value": "Aggregates"}},
            {"id": "", "name": "Sin código", "region": {"id": "ECS", "value": "Europe"}},
        ],
    ]

    def falso_descargar(url: str, relativa: str, *, params: dict, refrescar: bool = False) -> Path:
        destino = tmp_path / "paises.json"
        destino.write_text(json.dumps(payload), encoding="utf-8")
        return destino

    monkeypatch.setattr(worldbank, "descargar", falso_descargar)
    assert worldbank.metadatos_paises() == {"ESP": "Spain"}


def test_ultimo_anio_y_valor_en() -> None:
    serie = [
        {"iso3": "ESP", "anio": 2023, "valor": 83.4, "estado": None},
        {"iso3": "ESP", "anio": 2024, "valor": None, "estado": None},
    ]
    assert worldbank.ultimo_anio(serie) == 2023
    assert worldbank.valor_en(serie, 2023) == 83.4
    assert worldbank.valor_en(serie, 2024) is None
