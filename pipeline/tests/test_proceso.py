"""Pruebas de la orquestación de `sieuskadi actualizar` (sin red)."""

import json
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from sieuskadi import proceso

REGIONAL = "eurostat:regional"
MUNDIAL = "worldbank:W"

INDICADOR: dict[str, Any] = {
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

UNIVERSOS = {
    "ue27": ["ESP", "FRA"],
    "ocde": ["ESP", "FRA"],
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


def _tabla(anios: range = range(2019, 2024)) -> pd.DataFrame:
    filas = []
    for anio in anios:
        filas.extend(
            [
                _fila("ES21", anio, 84.7, REGIONAL),
                _fila("ESP", anio, 84.0, REGIONAL),
                _fila("ESP", anio, 84.0, MUNDIAL),
                _fila("FRA", anio, 85.0, MUNDIAL),
            ]
        )
    return pd.DataFrame(filas, columns=["geo_iso3", "anio", "valor", "estado", "fuente"])


def _tabla_gdl() -> pd.DataFrame:
    filas = []
    for anio in range(2019, 2024):
        filas.extend(
            [
                _fila("ES21", anio, 0.947, "gdl:shdi"),
                _fila("ESP", anio, 0.918, "gdl:shdi"),
                _fila("FRA", anio, 0.920, "gdl:shdi"),
            ]
        )
    return pd.DataFrame(filas, columns=["geo_iso3", "anio", "valor", "estado", "fuente"])


@pytest.fixture
def entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(proceso.config, "indicadores_de_fase", lambda fase: [INDICADOR])
    monkeypatch.setattr(proceso.config, "universos", lambda: UNIVERSOS)
    monkeypatch.setattr(
        proceso.worldbank,
        "metadatos_paises",
        lambda refrescar=False: {"ESP": "Spain", "FRA": "France"},
    )
    monkeypatch.setattr(
        proceso.worldbank,
        "serie",
        lambda indicador, refrescar=False: [
            {"iso3": "ESP", "anio": 2023, "valor": 48_000_000.0},
            {"iso3": "FRA", "anio": 2023, "valor": 68_000_000.0},
        ],
    )
    monkeypatch.setattr(
        proceso.transformar,
        "transformar_indicador",
        lambda indicador, refrescar=False: _tabla(),
    )


def test_actualizar_exporta_json_csv_y_manifiesto(entorno: None, tmp_path: Path) -> None:
    resultado = proceso.actualizar(fase=1, directorio=tmp_path, actualizado="2026-12-11")

    assert len(resultado.exportados) == 1
    assert resultado.errores == []
    assert resultado.bloqueados == []
    assert resultado.manifiesto is not None
    assert resultado.manifiesto.actualizado == "2026-12-11"
    assert (tmp_path / "indicadores" / "prueba.json").exists()
    assert (tmp_path / "indicadores" / "prueba.csv").exists()
    datos = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert datos["indicadores"][0]["id"] == "prueba"
    assert (tmp_path / "resumen.json").exists()
    assert (tmp_path / "paises.json").exists()
    modelo = resultado.exportados[0].modelo
    assert modelo is not None
    assert modelo.universos["mundo"].completo.puesto == 2
    assert len(modelo.serie_puesto.completo) == 5
    assert len(modelo.serie_puesto.tamano_parecido) == 5


def test_actualizar_bloquea_sin_exportar(
    entorno: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tabla = _tabla()
    tabla.loc[(tabla["geo_iso3"] == "ESP") & (tabla["fuente"] == REGIONAL), "valor"] = 100.0
    tabla.loc[(tabla["geo_iso3"] == "ESP") & (tabla["fuente"] == MUNDIAL), "valor"] = 120.0
    tabla.loc[tabla["geo_iso3"] == "ES21", "valor"] = 10.0
    monkeypatch.setattr(
        proceso.transformar,
        "transformar_indicador",
        lambda indicador, refrescar=False: tabla,
    )

    resultado = proceso.actualizar(fase=1, directorio=tmp_path, actualizado="2026-12-11")

    assert len(resultado.bloqueados) == 1
    assert resultado.exportados == []
    assert resultado.manifiesto is None
    assert not (tmp_path / "indicadores" / "prueba.json").exists()


def test_actualizar_registra_errores_sin_parar(
    entorno: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def falla(indicador: Any, refrescar: bool = False) -> pd.DataFrame:
        raise FileNotFoundError("falta el SHDI")

    monkeypatch.setattr(proceso.transformar, "transformar_indicador", falla)

    resultado = proceso.actualizar(fase=1, directorio=tmp_path, actualizado="2026-12-11")

    assert len(resultado.errores) == 1
    assert "FileNotFoundError" in resultado.errores[0].detalle
    assert resultado.manifiesto is None


def test_sin_shdi_omite_el_idh_y_conserva_el_json_publicado(
    entorno: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    indicador_gdl = {
        **INDICADOR,
        "id": "idh",
        "regional": {"fuente": "globaldatalab_shdi"},
        "mundial": {"fuente": "globaldatalab_shdi"},
    }
    monkeypatch.setattr(proceso.config, "indicadores_de_fase", lambda fase: [indicador_gdl])
    monkeypatch.setattr(proceso.gdl, "disponible", lambda *args, **kwargs: True)
    monkeypatch.setattr(proceso.gdl, "version", lambda *args, **kwargs: "10.2")
    monkeypatch.setattr(
        proceso.transformar,
        "transformar_indicador",
        lambda indicador, refrescar=False: _tabla_gdl(),
    )

    proceso.actualizar(fase=1, directorio=tmp_path, actualizado="2026-12-11")
    ruta_json = tmp_path / "indicadores" / "idh.json"
    publicado = ruta_json.read_text(encoding="utf-8")
    assert (
        "idh"
        in json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["indicadores"][0][
            "id"
        ]
    )

    monkeypatch.setattr(proceso.gdl, "disponible", lambda *args, **kwargs: False)
    resultado = proceso.actualizar(fase=1, directorio=tmp_path, actualizado="2026-12-12")

    assert resultado.exportados == []
    assert [estado.id for estado in resultado.omitidos] == ["idh"]
    assert "se conserva el JSON publicado" in resultado.omitidos[0].detalle
    assert ruta_json.read_text(encoding="utf-8") == publicado
    manifiesto = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert [entrada["id"] for entrada in manifiesto["indicadores"]] == ["idh"]
    resumen = json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))
    assert [entrada["id"] for entrada in resumen["indicadores"]] == ["idh"]


def test_solo_no_reescribe_el_manifiesto(entorno: None, tmp_path: Path) -> None:
    resultado = proceso.actualizar(
        fase=1,
        solo="prueba",
        directorio=tmp_path,
        actualizado="2026-12-11",
    )

    assert len(resultado.exportados) == 1
    assert resultado.manifiesto is None
    assert (tmp_path / "indicadores" / "prueba.json").exists()
    assert not (tmp_path / "manifest.json").exists()


def test_fecha_invalida_falla(entorno: None) -> None:
    with pytest.raises(ValueError, match="Fecha no válida"):
        proceso.actualizar(fase=1, actualizado="2026-13-40")


def test_solo_desconocido_falla(entorno: None) -> None:
    with pytest.raises(ValueError, match="no_existe"):
        proceso.actualizar(fase=1, solo="no_existe")


def test_formatear_resume_los_estados(entorno: None, tmp_path: Path) -> None:
    resultado = proceso.actualizar(fase=1, directorio=tmp_path, actualizado="2026-12-11")
    texto = proceso.formatear(resultado)

    assert "prueba" in texto
    assert "exportado" in texto
    assert "mundo 2/3" in texto
    assert "1 exportados, 0 bloqueados, 0 omitidos, 0 errores." in texto
